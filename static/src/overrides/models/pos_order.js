/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { PosOrder } from "@point_of_sale/app/models/pos_order";

patch(PosOrder.prototype, {
    setup(vals) {
        const result = super.setup(vals);
        if (!Array.isArray(this.payment_ids)) {
            this.payment_ids = [];
        }
        if (!this._hasValidTrackingNumber()) {
            this.tracking_number = this._buildSafeTrackingNumber();
        }
        return result;
    },

    _hasValidTrackingNumber() {
        return (
            this.tracking_number &&
            !Number.isNaN(Number.parseInt(this.tracking_number, 10))
        );
    },

    _buildSafeTrackingNumber() {
        const sessionId = Number.isInteger(this.session?.id)
            ? this.session.id
            : Number.isFinite(Number(this.session?.id))
            ? Number(this.session.id)
            : 0;
        const sequenceNumber = Number.isInteger(this.sequence_number)
            ? this.sequence_number
            : Number.isFinite(Number(this.sequence_number))
            ? Number(this.sequence_number)
            : 0;

        if (sessionId === 0 && sequenceNumber === 0) {
            return "";
        }
        return ((sessionId % 10) * 100 + (sequenceNumber % 100)).toString();
    },

    get taxTotals() {
        if (!Array.isArray(this.payment_ids)) {
            this.payment_ids = [];
        }
        return super.taxTotals;
    },

    /**
     * Make sure customer_reference is part of the data object handed
     * to the receipt template (props.data in OrderReceipt).
     */
    export_for_printing(baseUrl, headerData) {
        const result = super.export_for_printing(...arguments);
        result.customer_reference = this.customer_reference;
        return result;
    },
});
