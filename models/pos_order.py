# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PosOrder(models.Model):
    _inherit = 'pos.order'

    customer_reference = fields.Char(
        string='Customer Reference',
        size=30,
        help='Mandatory reference entered by the cashier on the '
             'Payment Screen before the order can be validated.',
    )

    @api.model
    def _load_pos_data_fields(self, config_id):
        """Odoo 18 POS loads model fields into the frontend through this
        classmethod (replaces the older `_loader_params_pos_order`).
        We simply add our field to the list so it is available on the
        JS `Order` model (this.currentOrder.customer_reference)."""
        params = super()._load_pos_data_fields(config_id)
        if 'customer_reference' not in params:
            params.append('customer_reference')
        return params

    @api.constrains('customer_reference')
    def _check_customer_reference(self):
        """Server-side safety net in case an order reaches the backend
        without going through the POS UI validation (e.g. import, API)."""
        for order in self:
            if order.customer_reference and len(order.customer_reference) > 30:
                raise ValidationError(
                    _('Customer Reference cannot exceed 30 characters.')
                )
