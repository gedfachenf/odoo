from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_author = fields.Boolean(string="Is Author")
    is_publisher = fields.Boolean(string="Is Publisher")
    is_library_member = fields.Boolean(string="Is Library Member")
    published_book_ids = fields.One2many(
        "library.book",
        "publisher_id",
        string="Published Books",
    )
    authored_book_ids = fields.Many2many(
        "library.book",
        "library_book_author_rel",
        "author_id",
        "book_id",
        string="Authored Books",
    )
    published_book_count = fields.Integer(
        compute="_compute_published_book_count"
    )
    authored_book_count = fields.Integer(
        compute="_compute_authored_book_count"
    )

    def _compute_published_book_count(self):
        for partner in self:
            partner.published_book_count = len(partner.published_book_ids)

    def _compute_authored_book_count(self):
        for partner in self:
            partner.authored_book_count = len(partner.authored_book_ids)

    def action_view_published_books(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Published Books",
            "res_model": "library.book",
            "view_mode": "list,form",
            "domain": [("publisher_id", "=", self.id)],
        }

    def action_view_authored_books(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Authored Books",
            "res_model": "library.book",
            "view_mode": "list,form",
            "domain": [("author_ids", "in", self.id)],
        }