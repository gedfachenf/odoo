from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class LibraryMember(models.Model):
    _name = "library.member"
    _description = "Library Member"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(
        string="Member Name",
        required=True,
        tracking=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Related Contact",
        ondelete="cascade",
    )
    email = fields.Char(string="Email", related="partner_id.email", store=True)
    phone = fields.Char(string="Phone", related="partner_id.phone", store=True)
    image_128 = fields.Image(
        string="Image",
        related="partner_id.image_128",
        store=True,
    )
    member_number = fields.Char(
        string="Member Number",
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    date_join = fields.Date(
        string="Join Date",
        default=fields.Date.today,
        required=True,
    )
    date_expiry = fields.Date(string="Expiry Date")
    state = fields.Selection(
        [
            ("active", "Active"),
            ("inactive", "Inactive"),
            ("suspended", "Suspended"),
        ],
        string="Status",
        default="active",
        tracking=True,
    )
    active = fields.Boolean(default=True)
    borrow_ids = fields.One2many(
        "library.borrow",
        "member_id",
        string="Borrow Records",
    )
    borrow_count = fields.Integer(
        string="Active Borrows",
        compute="_compute_borrow_count",
    )
    total_borrow_count = fields.Integer(
        string="Total Borrows",
        compute="_compute_total_borrow_count",
    )
    max_borrow_limit = fields.Integer(
        string="Max Borrow Limit",
        default=5,
        required=True,
    )
    notes = fields.Text(string="Notes")
    color = fields.Integer(string="Color Index")

    # --- Computed ---

    @api.depends("borrow_ids")
    def _compute_borrow_count(self):
        for member in self:
            member.borrow_count = len(
                member.borrow_ids.filtered(lambda b: b.state == "borrowed")
            )

    @api.depends("borrow_ids")
    def _compute_total_borrow_count(self):
        for member in self:
            member.total_borrow_count = len(member.borrow_ids)

    # --- CRUD ---

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("member_number", _("New")) == _("New"):
                vals["member_number"] = self.env[
                    "ir.sequence"
                ].next_by_code("library.member") or _("New")
            # Create partner if not provided
            if not vals.get("partner_id"):
                partner = self.env["res.partner"].create(
                    {
                        "name": vals.get("name"),
                        "email": vals.get("email"),
                        "phone": vals.get("phone"),
                        "is_library_member": True,
                    }
                )
                vals["partner_id"] = partner.id
        return super().create(vals_list)

    # --- Constraints ---

    @api.constrains("max_borrow_limit")
    def _check_max_borrow_limit(self):
        for member in self:
            if member.max_borrow_limit < 1:
                raise ValidationError(
                    _("Max borrow limit must be at least 1.")
                )

    # --- Actions ---

    def action_activate(self):
        self.write({"state": "active"})

    def action_deactivate(self):
        self.write({"state": "inactive"})

    def action_suspend(self):
        self.write({"state": "suspended"})

    def action_view_borrows(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Borrow Records"),
            "res_model": "library.borrow",
            "view_mode": "list,form",
            "domain": [("member_id", "=", self.id)],
        }

    # --- Display Name ---

    def _compute_display_name(self):
        # Odoo 19: override _compute_display_name instead of name_get()
        for member in self:
            member.display_name = f"{member.name} ({member.member_number})"