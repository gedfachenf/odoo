from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError  # Added missing ValidationError
import datetime


class LibraryBorrow(models.Model):
    _name = "library.borrow"
    _description = "Book Borrowing"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "borrow_date desc"

    ref = fields.Char(
        string="Reference",
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
   
    book_id = fields.Many2one(
        "library.book",
        string="Book",
        required=True,
        tracking=True,
    )
   
    member_id = fields.Many2one(
        "library.member",
        string="Member",
        required=True,
        tracking=True,
    )

    borrow_date = fields.Date(
        string="Borrow Date",
        default=fields.Date.today,
        required=True,
        tracking=True,
    )
   
    due_date = fields.Date(
        string="Due Date",
        required=True,
        tracking=True,
    )
    return_date = fields.Date(
        string="Return Date",
        tracking=True,
    )
    state = fields.Selection(
        [
            ("borrowed", "Borrowed"),
            ("returned", "Returned"),
            ("overdue", "Overdue"),
        ],
        string="Status",
        default="borrowed",
        tracking=True,
        copy=False,
    )
    actual_return_date = fields.Date(string="Actual Return Date")
    days_overdue = fields.Integer(
        string="Days Overdue",
        compute="_compute_days_overdue",
        store=True,
    )
    fine_amount = fields.Float(
        string="Fine Amount",
        compute="_compute_fine_amount",
        store=True,
        digits=(10, 2),
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )
    notes = fields.Text(string="Notes")
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
    )

    # --- Computed ---

    @api.depends("due_date", "return_date", "state")
    def _compute_days_overdue(self):
        today = fields.Date.today()
        for record in self:
            if record.state == "borrowed" and record.due_date:
                if record.due_date < today:
                    record.days_overdue = (today - record.due_date).days
                else:
                    record.days_overdue = 0
            elif record.state == "returned" and record.actual_return_date and record.due_date:
                if record.actual_return_date > record.due_date:
                    record.days_overdue = (
                        record.actual_return_date - record.due_date
                    ).days
                else:
                    record.days_overdue = 0
            else:
                record.days_overdue = 0

    @api.depends("days_overdue")
    def _compute_fine_amount(self):
        fine_per_day = 1.0  # $1 per day
        for record in self:
            record.fine_amount = max(record.days_overdue, 0) * fine_per_day

    # --- Onchange ---

    @api.onchange("borrow_date")
    def _onchange_borrow_date(self):
        if self.borrow_date:
            self.due_date = self.borrow_date + datetime.timedelta(days=14)

    @api.onchange("book_id")
    def _onchange_book_id(self):
        # Odoo 19: warning dicts returned from onchange are ignored.
        # Use self.env.add_to_compute() for field recomputes, or raise
        # a UserError / ValidationError for hard stops. Soft warnings are
        # shown via a constraint with a clear message instead.
        pass

    @api.constrains("book_id")
    def _check_book_available(self):
        for record in self:
            if record.state == "borrowed" and record.book_id and record.book_id.state not in ("available", "borrowed"):
                raise ValidationError(
                    _(
                        "Book '%s' is currently not available (status: %s).",
                        record.book_id.name,
                        record.book_id.state,
                    )
                )

    # --- CRUD ---

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("ref", _("New")) == _("New"):
                vals["ref"] = self.env["ir.sequence"].next_by_code(
                    "library.borrow"
                ) or _("New")
        records = super().create(vals_list)
        for record in records:
            record._update_book_state()
        return records

    def write(self, vals):
        res = super().write(vals)
        if "state" in vals:
            for record in self:
                record._update_book_state()
        return res

    def _update_book_state(self):
        for record in self:
            if record.state == "borrowed" and record.book_id.state == "available":
                record.book_id.state = "borrowed"
            elif record.state == "returned" and record.book_id.state == "borrowed":
                other_borrows = self.env["library.borrow"].search_count(
                    [
                        ("book_id", "=", record.book_id.id),
                        ("state", "=", "borrowed"),
                    ]
                )
                if other_borrows == 0:
                    record.book_id.state = "available"

    # --- Constraints ---

    @api.constrains("due_date", "borrow_date")
    def _check_dates(self):
        for record in self:
            if record.due_date and record.borrow_date and record.due_date < record.borrow_date:
                raise ValidationError(
                    _("Due date cannot be before borrow date.")
                )

    @api.constrains("member_id")
    def _check_member_limit(self):
        for record in self:
            if record.state == "borrowed" and record.member_id:
                active_count = self.search_count(
                    [
                        ("member_id", "=", record.member_id.id),
                        ("state", "=", "borrowed"),
                    ]
                )
                if active_count > record.member_id.max_borrow_limit:
                    raise ValidationError(
                        _(
                            "Member '%s' has reached the maximum borrow limit of %d.",
                            record.member_id.name,
                            record.member_id.max_borrow_limit,
                        )
                    )

    @api.constrains("member_id")
    def _check_member_active(self):
        for record in self:
            if record.member_id and record.member_id.state != "active":
                raise ValidationError(
                    _(
                        "Member '%s' is not active. Only active members can borrow books.",
                        record.member_id.name,
                    )
                )

    # --- Actions ---

    def action_return_book(self):
        self.ensure_one()
        if self.state != "borrowed":
            raise UserError(_("Only borrowed books can be returned."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Return Book"),
            "res_model": "library.return.wizard",
            "view_mode": "form",
            "context": {
                "default_borrow_id": self.id,
            },
            "target": "new",
        }

    def action_mark_overdue(self):
        overdue_records = self.search(
            [
                ("state", "=", "borrowed"),
                ("due_date", "<", fields.Date.today()),
            ]
        )
        overdue_records.write({"state": "overdue"})
        for record in overdue_records:
            record.activity_schedule(
                "mail.mail_activity_data_warning",
                summary=_("Book overdue: %s", record.book_id.name),
                user_id=record.create_uid.id,
            )
        return True

    # --- Cron Method ---

    @api.model
    def _cron_check_overdue(self):
        # ✅ Fixed: Completed the cut-off execution logic safely
        overdue = self.search(
            [
                ("state", "=", "borrowed"),
                ("due_date", "<", fields.Date.today()),
            ]
        )
        for record in overdue:
            record.state = "overdue"
