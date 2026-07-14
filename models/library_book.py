from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_round
import datetime


class LibraryBookCategory(models.Model):
    _name = "library.book.category"
    _description = "Book Category"
    _parent_name = "parent_id"
    _parent_store = True
    _order = "complete_name"

    name = fields.Char(string="Category Name", required=True, translate=True)
    parent_id = fields.Many2one(
        "library.book.category",
        string="Parent Category",
        index=True,
        ondelete="cascade",
    )
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many(
        "library.book.category", "parent_id", string="Child Categories"
    )
    complete_name = fields.Char(
        string="Complete Name",
        compute="_compute_complete_name",
        recursive=True,
        store=True,
    )
    book_count = fields.Integer(compute="_compute_book_count")
    color = fields.Integer(string="Color Index")
    active = fields.Boolean(default=True)

    @api.depends("name", "parent_id.complete_name")
    def _compute_complete_name(self):
        for category in self:
            if category.parent_id:
                category.complete_name = (
                    f"{category.parent_id.complete_name} / {category.name}"
                )
            else:
                category.complete_name = category.name

    def _compute_book_count(self):
        for category in self:
            category.book_count = self.env["library.book"].search_count(
                [("category_id", "child_of", category.id)]
            )

    @api.constrains("parent_id")
    def _check_parent_recursion(self):
        if not self._check_recursion():
            raise ValidationError(_("You cannot create recursive categories."))

    def action_view_books(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Books"),
            "res_model": "library.book",
            "view_mode": "list,form",
            "domain": [("category_id", "child_of", self.id)],
        }


class LibraryBook(models.Model):
    _name = "library.book"
    _description = "Library Book"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(
        string="Title",
        required=True,
        tracking=True,
        translate=True,
    )
    isbn = fields.Char(
        string="ISBN",
        size=13,
        tracking=True,
        copy=False,
    )
    author_ids = fields.Many2many(
        "res.partner",
        "library_book_author_rel",
        "book_id",
        "author_id",
        string="Authors",
        domain=[("is_author", "=", True)],
    )
    publisher_id = fields.Many2one(
        "res.partner",
        string="Publisher",
        domain=[("is_publisher", "=", True)],
    )
    category_id = fields.Many2one(
        "library.book.category",
        string="Category",
        tracking=True,
    )
    tag_ids = fields.Many2many(
        "library.book.tag",
        string="Tags",
    )
    date_published = fields.Date(string="Publication Date")
    pages = fields.Integer(string="Number of Pages")
    description = fields.Html(string="Description", sanitize=True)
    cover_image = fields.Image(
        string="Cover Image",
        max_width=1024,
        max_height=1024,
    )
    cover_image_thumbnail = fields.Image(
        "Cover Thumbnail",
        related="cover_image",
        max_width=64,
        max_height=64,
        store=True,
    )
    price = fields.Float(string="Price", digits=(10, 2))
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )
    state = fields.Selection(
        [
            ("available", "Available"),
            ("borrowed", "Borrowed"),
            ("lost", "Lost"),
            ("damaged", "Damaged"),
        ],
        string="Status",
        default="available",
        tracking=True,
        copy=False,
    )
    active = fields.Boolean(default=True)
    ref = fields.Char(
        string="Reference",
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    borrow_count = fields.Integer(
        string="Times Borrowed",
        compute="_compute_borrow_count",
        store=True,
    )
    current_borrower_id = fields.Many2one(
        "library.member",
        string="Current Borrower",
        compute="_compute_current_borrower",
        store=True,
    )
    color = fields.Integer(string="Color Index")
    notes = fields.Text(string="Internal Notes")
    priority = fields.Selection(
        [("0", "Low"), ("1", "Normal"), ("2", "High")],
        string="Priority",
        default="1",
    )
    edition = fields.Char(string="Edition")
    language = fields.Selection(
        [
            ("en", "English"),
            ("fr", "French"),
            ("de", "German"),
            ("es", "Spanish"),
            ("ar", "Arabic"),
            ("zh", "Chinese"),
        ],
        string="Language",
        default="en",
    )
    rating = fields.Float(
        string="Rating",
        compute="_compute_rating",
        inverse="_inverse_rating",
        search="_search_rating",
    )
    rating_ids = fields.One2many(
        "library.book.rating",
        "book_id",
        string="Ratings",
    )

    # --- Computed Methods ---

    @api.depends("rating_ids.rating")
    def _compute_rating(self):
        for book in self:
            if book.rating_ids:
                book.rating = sum(book.rating_ids.mapped("rating")) / len(
                    book.rating_ids
                )
            else:
                book.rating = 0.0

    def _inverse_rating(self):
        for book in self:
            self.env["library.book.rating"].create(
                {
                    "book_id": book.id,
                    "rating": book.rating,
                    "partner_id": self.env.user.partner_id.id,
                }
            )

    def _search_rating(self, operator, value):
        ratings = self.env["library.book.rating"].search_read(
            [("rating", operator, value)], ["book_id"]
        )
        book_ids = [r["book_id"][0] for r in ratings if r["book_id"]]
        return [("id", "in", book_ids)]

    @api.depends("current_borrower_id")
    def _compute_borrow_count(self):
        Borrow = self.env["library.borrow"]
        for book in self:
            book.borrow_count = Borrow.search_count(
                [("book_id", "=", book.id)]
            )

    @api.depends("state")
    def _compute_current_borrower(self):
        for book in self:
            if book.state == "borrowed":
                borrow = self.env["library.borrow"].search(
                    [
                        ("book_id", "=", book.id),
                        ("state", "=", "borrowed"),
                    ],
                    limit=1,
                )
                book.current_borrower_id = borrow.member_id.id
            else:
                book.current_borrower_id = False

    # --- CRUD Overrides ---

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("ref", _("New")) == _("New"):
                vals["ref"] = self.env["ir.sequence"].next_by_code(
                    "library.book"
                ) or _("New")
        return super().create(vals_list)

    def copy(self, default=None):
        default = dict(default or {})
        default["name"] = _("%s (copy)", self.name)
        default["ref"] = _("New")
        return super().copy(default)

    def unlink(self):
        for book in self:
            if book.state == "borrowed":
                raise UserError(
                    _(
                        "You cannot delete the book '%s' because it is currently borrowed.",
                        book.name,
                    )
                )
        return super().unlink()

    # --- Constrains ---

    @api.constrains("isbn")
    def _check_isbn(self):
        for book in self:
            if book.isbn and len(book.isbn) != 13:
                raise ValidationError(
                    _("ISBN must be exactly 13 characters long.")
                )
            if book.isbn:
                existing = self.search(
                    [("isbn", "=", book.isbn), ("id", "!=", book.id)]
                )
                if existing:
                    raise ValidationError(
                        _(
                            "ISBN '%s' already exists for book '%s'.",
                            book.isbn,
                            existing.name,
                        )
                    )

    @api.constrains("pages")
    def _check_pages(self):
        for book in self:
            if book.pages < 0:
                raise ValidationError(_("Number of pages cannot be negative."))

    # --- Action Methods ---

    def action_set_available(self):
        self.write({"state": "available"})

    def action_set_lost(self):
        self.write({"state": "lost"})

    def action_set_damaged(self):
        self.write({"state": "damaged"})

    def action_borrow_book(self):
        self.ensure_one()
        if self.state != "available":
            raise UserError(_("Only available books can be borrowed."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Borrow Book"),
            "res_model": "library.borrow",
            "view_mode": "form",
            "context": {
                "default_book_id": self.id,
                "default_state": "borrowed",
            },
            "target": "new",
        }

    def action_view_borrows(self):
        self.ensure_one()
        borrows = self.env["library.borrow"].search([("book_id", "=", self.id)])
        return {
            "type": "ir.actions.act_window",
            "name": _("Borrow Records"),
            "res_model": "library.borrow",
            "view_mode": "list,form",
            "domain": [("id", "in", borrows.ids)],
        }

    # --- Onchange ---

    @api.onchange("category_id")
    def _onchange_category_id(self):
        if self.category_id:
            self.language = "en"  # Reset language on category change

    # --- Display Name / Search ---

    def _compute_display_name(self):
        # Odoo 19: override _compute_display_name instead of name_get()
        for book in self:
            book.display_name = f"{book.name} ({book.isbn})" if book.isbn else book.name

    @api.model
    def _name_search(self, name, domain=None, operator="ilike", limit=100, order=None):
        domain = domain or []
        if name:
            domain = [
                "|",
                "|",
                ("name", operator, name),
                ("isbn", operator, name),
                ("ref", operator, name),
            ] + domain
        return self._search(domain, limit=limit, order=order)


class LibraryBookTag(models.Model):
    _name = "library.book.tag"
    _description = "Book Tag"
    _order = "name"

    _name_uniq = models.Constraint(
        "unique(name)",
        "Tag name must be unique!",
    )

    name = fields.Char(string="Tag Name", required=True)
    color = fields.Integer(string="Color Index")
    book_ids = fields.Many2many(
        "library.book",
        "library_book_tag_rel",
        "tag_id",
        "book_id",
        string="Books",
    )


class LibraryBookRating(models.Model):
    _name = "library.book.rating"
    _description = "Book Rating"
    _rec_name = "book_id"
    _order = "create_date desc"

   
    _rating_range = models.Constraint(
        "CHECK(rating >= 0 AND rating <= 5)",
        "Rating must be between 0 and 5!",
    )

    book_id = fields.Many2one(
        "library.book",
        string="Book",
        required=True,
        ondelete="cascade",
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Rated By",
        required=True,
        default=lambda self: self.env.user.partner_id,
    )
    rating = fields.Float(
        string="Rating",
        required=True,
        digits=(2, 1),
    )
    comment = fields.Text(string="Comment")
    date = fields.Datetime(
        string="Date",
        default=fields.Datetime.now,
    )