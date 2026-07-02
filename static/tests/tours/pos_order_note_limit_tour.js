/** @odoo-module */

import { registry } from "@web/core/registry";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/tours/utils/payment_screen_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";

/**
 * Full journey:
 * 1. Add a product to the cart.
 * 2. Go to the payment screen and try to validate WITHOUT filling
 *    the Customer Reference -> expect the blocking popup.
 * 3. Close the popup, fill in a reference, validate successfully.
 */
registry.category("web_tour.tours").add("pos_order_note_limit_tour", {
    test: true,
    steps: () => [
        ...ProductScreen.clickDisplayedProduct("Test Product"),
        ...ProductScreen.clickPayButton(),

        // Try to validate with an empty reference.
        ...PaymentScreen.clickValidate(),
        Dialog.confirm("Customer Reference Required"),

        // Fill in the reference field and retry.
        {
            content: "Fill in the Customer Reference",
            trigger: ".customer-reference-input input",
            run: "text REF-TEST-001",
        },
        ...PaymentScreen.clickValidate(),
        ...PaymentScreen.receiptIsThere(),
    ],
});
