from odoo import models, fields, api, _
from odoo.exceptions import UserError


class LibraryReturnWizard(models.TransientModel):
    _name = "library.return.wizard"
    _description = "Return Book Wizard"

    borrow_id = fields.Many2one(
        "library.borrow",
        string="Borrow Record",
        required=True,
    )
    book_id = fields.Many2one(
        "library.book",
        string="Book",
        related="borrow_id.book_id",
        readonly=True,
    )
    member_id = fields.Many2one(
        "library.member",
        string="Member",
        related="borrow_id.member_id",
        readonly=True,
    )
    borrow_date = fields.Date(
        string="Borrow Date",
        related="borrow_id.borrow_date",
        readonly=True,
    )
    due_date = fields.Date(
        string="Due Date",
        related="borrow_id.due_date",
        readonly=True,
    )
    return_date = fields.Date(
        string="Return Date",
        default=fields.Date.today,
        required=True,
    )
    days_overdue = fields.Integer(
        string="Days Overdue",
        compute="_compute_days_overdue",
    )
    fine_amount = fields.Float(
        string="Fine Amount",
        compute="_compute_fine_amount",
        digits=(10, 2),
    )
    damaged = fields.Boolean(string="Book Damaged?")
    notes = fields.Text(string="Notes")

    @api.depends("return_date", "due_date")
    def _compute_days_overdue(self):
        for wizard in self:
            if wizard.return_date and wizard.due_date and wizard.return_date > wizard.due_date:
                wizard.days_overdue = (wizard.return_date - wizard.due_date).days
            else:
                wizard.days_overdue = 0

    @api.depends("days_overdue")
    def _compute_fine_amount(self):
        fine_per_day = 1.0
        for wizard in self:
            wizard.fine_amount = max(wizard.days_overdue, 0) * fine_per_day

    def action_return_book(self):
        self.ensure_one()
        values = {
            "state": "returned",
            "actual_return_date": self.return_date,
            "return_date": self.return_date,
        }
        if self.damaged:
            values_for_book = {"state": "damaged"}
            self.borrow_id.book_id.write(values_for_book)
        if self.notes:
            values["notes"] = self.notes
        self.borrow_id.write(values)

        # Create activity if there's a fine
        if self.fine_amount > 0:
            self.borrow_id.activity_schedule(
                "mail.mail_activity_data_todo",
                summary=_("Fine: %s for overdue return", self.fine_amount),
                note=_(
                    "Member %s has a fine of %s for returning book '%s' %d days late.",
                    self.member_id.name,
                    self.fine_amount,
                    self.book_id.name,
                    self.days_overdue,
                ),
            )

        return {"type": "ir.actions.act_window_close"}