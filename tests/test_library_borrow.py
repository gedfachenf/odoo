from odoo.tests import common, tagged
from odoo.exceptions import ValidationError, UserError
import datetime
from freezegun import freeze_time


@tagged("post_install", "-at_install")
class TestLibraryBorrow(common.TransactionCase):

    def setUp(self):
        super().setUp()
        self.Book = self.env["library.book"]
        self.Member = self.env["library.member"]
        self.Borrow = self.env["library.borrow"]
        self.Category = self.env["library.book.category"]
        self.Partner = self.env["res.partner"]

        self.category = self.Category.create({"name": "Test Category"})
        self.book = self.Book.create(
            {
                "name": "Test Book",
                "category_id": self.category.id,
                "state": "available",
            }
        )
        self.book2 = self.Book.create(
            {
                "name": "Test Book 2",
                "category_id": self.category.id,
                "state": "available",
            }
        )
        self.partner = self.Partner.create(
            {"name": "Test Member Partner"}
        )
        self.member = self.Member.create(
            {
                "name": "Test Member",
                "partner_id": self.partner.id,
                "max_borrow_limit": 2,
            }
        )

    def test_01_borrow_creation(self):
        """Test creating a borrow record changes book state."""
        borrow = self.Borrow.create(
            {
                "book_id": self.book.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today(),
                "due_date": datetime.date.today() + datetime.timedelta(days=14),
            }
        )
        self.assertEqual(borrow.state, "borrowed")
        self.assertEqual(self.book.state, "borrowed")

    def test_02_borrow_return(self):
        """Test returning a book changes states."""
        borrow = self.Borrow.create(
            {
                "book_id": self.book.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today(),
                "due_date": datetime.date.today() + datetime.timedelta(days=14),
            }
        )
        borrow.write(
            {
                "state": "returned",
                "actual_return_date": datetime.date.today(),
            }
        )
        self.assertEqual(borrow.state, "returned")
        self.assertEqual(self.book.state, "available")

    def test_03_due_date_before_borrow_date(self):
        """Test due date cannot be before borrow date."""
        with self.assertRaises(ValidationError):
            self.Borrow.create(
                {
                    "book_id": self.book.id,
                    "member_id": self.member.id,
                    "borrow_date": datetime.date.today(),
                    "due_date": datetime.date.today() - datetime.timedelta(days=1),
                }
            )

    def test_04_max_borrow_limit(self):
        """Test member cannot exceed borrow limit."""
        self.Borrow.create(
            {
                "book_id": self.book.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today(),
                "due_date": datetime.date.today() + datetime.timedelta(days=14),
            }
        )
        self.Borrow.create(
            {
                "book_id": self.book2.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today(),
                "due_date": datetime.date.today() + datetime.timedelta(days=14),
            }
        )
        book3 = self.Book.create(
            {
                "name": "Test Book 3",
                "category_id": self.category.id,
                "state": "available",
            }
        )
        with self.assertRaises(ValidationError):
            self.Borrow.create(
                {
                    "book_id": book3.id,
                    "member_id": self.member.id,
                    "borrow_date": datetime.date.today(),
                    "due_date": datetime.date.today() + datetime.timedelta(days=14),
                }
            )

    def test_05_overdue_computation(self):
        """Test overdue days and fine computation."""
        borrow = self.Borrow.create(
            {
                "book_id": self.book.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today() - datetime.timedelta(days=20),
                "due_date": datetime.date.today() - datetime.timedelta(days=6),
            }
        )
        # Force overdue state
        borrow.state = "overdue"
        self.assertGreater(borrow.days_overdue, 0)
        self.assertGreater(borrow.fine_amount, 0)

    def test_06_inactive_member_cannot_borrow(self):
        """Test inactive member cannot borrow."""
        self.member.state = "inactive"
        with self.assertRaises(ValidationError):
            self.Borrow.create(
                {
                    "book_id": self.book.id,
                    "member_id": self.member.id,
                    "borrow_date": datetime.date.today(),
                    "due_date": datetime.date.today() + datetime.timedelta(days=14),
                }
            )

    def test_07_return_wizard(self):
        """Test the return wizard."""
        borrow = self.Borrow.create(
            {
                "book_id": self.book.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today(),
                "due_date": datetime.date.today() + datetime.timedelta(days=14),
            }
        )
        wizard = self.env["library.return.wizard"].create(
            {
                "borrow_id": borrow.id,
                "return_date": datetime.date.today(),
            }
        )
        wizard.action_return_book()
        self.assertEqual(borrow.state, "returned")
        self.assertEqual(self.book.state, "available")

    def test_08_return_wizard_damaged(self):
        """Test the return wizard with damaged book."""
        borrow = self.Borrow.create(
            {
                "book_id": self.book.id,
                "member_id": self.member.id,
                "borrow_date": datetime.date.today(),
                "due_date": datetime.date.today() + datetime.timedelta(days=14),
            }
        )
        wizard = self.env["library.return.wizard"].create(
            {
                "borrow_id": borrow.id,
                "return_date": datetime.date.today(),
                "damaged": True,
                "notes": "Cover is torn",
            }
        )
        wizard.action_return_book()
        self.assertEqual(self.book.state, "damaged")