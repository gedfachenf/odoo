# pos_order_note_limit (Odoo 18)

Adds a mandatory **Customer Reference** field to the POS Payment Screen,
without modifying any Odoo core files.

## Architecture

| Layer | File | Purpose |
|---|---|---|
| Model | `models/pos_order.py` | Adds `customer_reference` (Char, 30) to `pos.order`; exposes it to the POS frontend via `_load_pos_data_fields`; adds a server-side length constraint. |
| Security | `security/security.xml` | New group `POS Manager Advanced` (implies `point_of_sale.group_pos_manager`). |
| Backend views | `views/pos_order_views.xml` | Adds the field to the POS Order form (editable only for the new group, read-only otherwise) and to the tree/list view. |
| POS UI logic | `static/src/overrides/components/payment_screen/payment_screen.js` | Patches `PaymentScreen.validateOrder` to block validation with a popup if the reference is empty or over 30 chars. |
| POS UI template | `static/src/overrides/components/payment_screen/payment_screen.xml` | Injects the input field into the Payment Screen via OWL template inheritance (`t-inherit`). |
| Receipt data | `static/src/overrides/models/pos_order.js` | Patches the frontend `PosOrder.export_for_printing` so the value reaches the receipt template. |
| Receipt template | `static/src/overrides/components/order_receipt/order_receipt.xml` | Prints "Ref: ..." on the customer receipt. |

## How the pieces connect

1. Cashier types into the input on the Payment Screen → stored on
   `currentOrder.customer_reference` (in-memory JS order object).
2. On "Validate", the patched `validateOrder()` checks the value before
   calling `super.validateOrder()`. Empty/too-long → `AlertDialog` popup,
   validation is stopped.
3. On sync, the field travels to the backend automatically because it's
   declared as a real field on `pos.order` and listed in
   `_load_pos_data_fields`.
4. Backend form/tree views show it; only `POS Manager Advanced` members
   can edit it after sync (enforced at the *view* level via the
   `groups="..."` / `groups="!..."` attributes).
5. `export_for_printing` includes it in the data object so the receipt
   template can render it.

## Install (fresh database)

```bash
# Copy the module into your addons path, then:
odoo-bin -d your_db -i pos_order_note_limit --dev=all
```

Restart Odoo, refresh the POS session (frontend assets are bundled, so a
hard refresh / cache clear may be needed after code changes).

## Notes / things to double-check against your exact 18.0 build

Odoo 18's POS frontend architecture changed the way models are loaded and
UI services are injected (`this.dialog` instead of the older `this.popup`
in some minor versions). If `this.dialog.add(AlertDialog, ...)` doesn't
match your installed build, check:

- `addons/point_of_sale/app/screens/payment_screen/payment_screen.js`
- `addons/point_of_sale/app/models/pos_order.js`
- `addons/point_of_sale/app/screens/receipt_screen/receipt/order_receipt.xml`

...for the exact class/service names in your version and adjust the
imports accordingly. The overall pattern (patch + t-inherit) will still
apply.

## Automated tests (bonus)

Two layers of tests are included:

**Backend (Python, `tests/test_pos_order_customer_reference.py`)**
Uses `point_of_sale`'s own `TestPoSCommon` helper to spin up a working
config/session, then checks:
- the field saves correctly through `sync_from_ui`
- the 30-character constraint raises `ValidationError`
- exactly 30 characters is accepted
- `customer_reference` is present in `_load_pos_data_fields`
- the `POS Manager Advanced` group correctly implies `group_pos_manager`

**Frontend (JS tour, `static/tests/tours/pos_order_note_limit_tour.js`
+ `tests/test_frontend.py`)**
Drives an actual headless-browser POS session: adds a product, tries to
validate with an empty reference (expects the blocking popup), fills the
field in, and validates successfully.

Run everything with:

```bash
odoo-bin -d test_db -i pos_order_note_limit --test-enable \
  --test-tags pos_order_note_limit --stop-after-init
```

> The tour step helpers (`ProductScreen`, `PaymentScreen`, `Dialog`) are
> imported from `point_of_sale`'s own test-util modules. Their exact
> paths/exports can shift between 18.0 point releases — if imports fail,
> check `addons/point_of_sale/static/tests/tours/utils/` in your install
> and adjust accordingly.

## Testing checklist (matches Acceptance Criteria)

- [ ] Module installs without errors on a fresh DB
- [ ] No core files modified (only new module, uses inheritance)
- [ ] Payment screen blocks validation when field is empty
- [ ] Receipt prints the Customer Reference
- [ ] Backend form/tree show the field
- [ ] Only "POS Manager Advanced" users can edit it after sync
