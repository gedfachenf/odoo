from odoo import models, fields


class PosPayment(models.Model):
    _inherit = 'pos.payment'

    # Stub field to satisfy views that reference this field when
    # the pos_online_payment module is not installed. This keeps the
    # POS frontend from crashing while still being safe and reversible.
    online_account_payment_id = fields.Many2one(
        'account.payment', string='Online accounting payment', readonly=True
    )
