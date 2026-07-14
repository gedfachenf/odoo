from odoo import http
from odoo.http import request, content_disposition
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from odoo.addons.website.controllers.main import QueryURL
import json


class LibraryController(http.Controller):
    """Public website controller for library."""

    @http.route(
        "/library/books",
        type="http",
        auth="public",
        website=True,
    )
    def library_books(self, page=1, **kwargs):
        """Display available books on website."""
        domain = [("state", "=", "available")]
        books = request.env["library.book"].sudo().search(
            domain, limit=20, offset=(page - 1) * 20
        )
        total = request.env["library.book"].sudo().search_count(domain)

        values = {
            "books": books,
            "pager": portal_pager(
                url="/library/books",
                total=total,
                page=page,
                step=20,
            ),
        }
        return request.render("library_management.library_books_page", values)

    @http.route(
        "/library/book/<model('library.book'):book>",
        type="http",
        auth="public",
        website=True,
    )
    def library_book_detail(self, book, **kwargs):
        """Display book detail on website."""
        if not book.exists():
            return request.not_found()
        values = {"book": book.sudo()}
        return request.render("library_management.library_book_detail_page", values)

    @http.route(
        "/library/search",
        type="jsonrpc",
        auth="public",
    )
    def library_search(self, query="", **kwargs):
        """JSON endpoint for book search."""
        domain = [("state", "=", "available")]
        if query:
            domain = [
                "|",
                "|",
                ("name", "ilike", query),
                ("isbn", "ilike", query),
                ("author_ids.name", "ilike", query),
            ] + domain
        books = request.env["library.book"].sudo().search_read(
            domain,
            fields=["name", "isbn", "state"],
            limit=10,
        )
        return books

    @http.route(
        "/api/library/books",
        type="jsonrpc",
        auth="user",
    )
    def api_get_books(self, **kwargs):
        """REST-like JSON API for authenticated users."""
        domain = []
        if kwargs.get("state"):
            domain.append(("state", "=", kwargs.get("state")))
        if kwargs.get("category"):
            domain.append(("category_id.name", "ilike", kwargs.get("category")))

        books = request.env["library.book"].search_read(
            domain,
            fields=[
                "name", "isbn", "state", "category_id",
                "author_ids", "price", "date_published",
            ],
            limit=kwargs.get("limit", 80),
            offset=kwargs.get("offset", 0),
            order=kwargs.get("order", "name"),
        )
        return books

    @http.route(
        "/api/library/borrow",
        type="jsonrpc",
        auth="user",
        methods=["POST"],
    )
    def api_create_borrow(self, **kwargs):
        """API endpoint to create a borrow record."""
        book_id = kwargs.get("book_id")
        member_id = kwargs.get("member_id")
        if not book_id or not member_id:
            return {"error": "book_id and member_id are required"}

        borrow = request.env["library.borrow"].sudo().create(
            {
                "book_id": book_id,
                "member_id": member_id,
            }
        )
        return {"id": borrow.id, "ref": borrow.ref, "state": borrow.state}

    @http.route(
        "/library/export/books",
        type="http",
        auth="user",
    )
    def export_books_csv(self, **kwargs):
        """Export books as CSV."""
        import io
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Reference", "Title", "ISBN", "Category", "State", "Price"])

        books = request.env["library.book"].sudo().search([])
        for book in books:
            writer.writerow([
                book.ref,
                book.name,
                book.isbn or "",
                book.category_id.name or "",
                book.state,
                book.price,
            ])

        content = output.getvalue().encode("utf-8")
        return request.make_response(
            content,
            headers=[
                ("Content-Type", "text/csv"),
                ("Content-Disposition", content_disposition("library_books.csv")),
            ],
        )


class LibraryPortal(CustomerPortal):
    """Extend portal with library features."""

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "borrow_count" in counters:
            borrow_count = request.env["library.borrow"].search_count(
                [("member_id.partner_id.user_ids", "in", request.env.user.ids)]
            )
            values["borrow_count"] = borrow_count
        return values

    @http.route(
        "/my/borrows",
        type="http",
        auth="user",
        website=True,
    )
    def portal_my_borrows(self, page=1, **kwargs):
        """Display user's borrow records in portal."""
        domain = [("member_id.partner_id.user_ids", "in", request.env.user.ids)]
        borrows = request.env["library.borrow"].search(
            domain, order="borrow_date desc"
        )
        values = {
            "borrows": borrows,
            "page_name": "borrows",
        }
        return request.render("library_management.portal_my_borrows", values)