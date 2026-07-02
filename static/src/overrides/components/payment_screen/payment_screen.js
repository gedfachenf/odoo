/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";

patch(PaymentScreen.prototype, {
    /**
     * Block validation with a friendly popup if the mandatory
     * Customer Reference has not been filled in.
     */
    async validateOrder(isForceValidate) {
        const order = this.currentOrder;
        const reference = (order.customer_reference || "").trim();

        if (!reference) {
            this.dialog.add(AlertDialog, {
                title: _t("Customer Reference Required"),
                body: _t(
                    "Please enter a Customer Reference (max 30 characters) " +
                        "before validating this order."
                ),
            });
            return;
        }

        if (reference.length > 30) {
            this.dialog.add(AlertDialog, {
                title: _t("Customer Reference Too Long"),
                body: _t("Customer Reference cannot exceed 30 characters."),
            });
            return;
        }

        return super.validateOrder(...arguments);
    },

    /**
     * Called from the template's t-model / onchange to keep the value
     * on the order object as the cashier types.
     */
    onCustomerReferenceChange(ev) {
        this.currentOrder.customer_reference = ev.target.value.slice(0, 30);
    },
});
