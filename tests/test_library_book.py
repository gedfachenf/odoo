from odoo.tests import common, tagged
from odoo.exceptions import ValidationError
import datetime


@tagged("post_install", "-at_install")
class TestLibraryBook(common.TransactionCase):

    def setUp(self):
        super().setUp()
        self.Book = self.env["library.book"]
        self.Category = self.env["library.book.category"]
        self.Partner = self.env["res.partner"]

        self.category_fiction = self.Category.create(
            {"name": "Fiction"}
        )
        self.author = self.Partner.create(
            {
                "name": "J.K. Rowling",
                "is_author": True,
            }
        )
        self.publisher = self.Partner.create(
            {
                "name": "Bloomsbury",
                "is_publisher": True,
            }
        )
        self.book = self.Book.create(
            {
                "name": "Harry Potter",
                "isbn": "9780747532699",
                "category_id": self.category_fiction.id,
                "author_ids": [(6, 0, [self.author.id])],
                "publisher_id": self.publisher.id,
                "pages": 309,
                "price": 15.99,
            }
        )

    def test_01_book_creation(self):
        """Test book is created with correct defaults."""
        self.assertEqual(self.book.state, "available")
        self.assertTrue(self.book.ref != "New")
        self.assertEqual(self.book.name, "Harry Potter")

    def test_02_book_sequence(self):
        """Test book reference sequence."""
        book2 = self.Book.create(
            {"name": "Book 2", "category_id": self.category_fiction.id}
        )
        self.assertNotEqual(self.book.ref, book2.ref)

    def test_03_isbn_validation(self):
        """Test ISBN length validation."""
        with self.assertRaises(ValidationError):
            self.Book.create(
                {
                    "name": "Bad ISBN Book",
                    "isbn": "123",  # Too short
                    "category_id": self.category_fiction.id,
                }
            )

    def test_04_isbn_unique(self):
        """Test ISBN uniqueness."""
        with self.assertRaises(ValidationError):
            self.Book.create(
                {
                    "name": "Duplicate ISBN",
                    "isbn": "9780747532699",  # Same as self.book
                    "category_id": self.category_fiction.id,
                }
            )

    def test_05_negative_pages(self):
        """Test pages cannot be negative."""
        with self.assertRaises(ValidationError):
            self.Book.create(
                {
                    "name": "Negative Pages",
                    "pages": -10,
                    "category_id": self.category_fiction.id,
                }
            )

    def test_06_name_get(self):
        """Test name_get includes ISBN."""
        name = self.book.name_get()[0]
        self.assertIn("9780747532699", name[1])

    def test_07_name_search(self):
        """Test search by ISBN."""
        results = self.Book._name_search("9780747532699")
        self.assertIn(self.book.id, results)

    def test_08_copy(self):
        """Test copy adds (copy) suffix."""
        copied = self.book.copy()
        self.assertIn("(copy)", copied.name)

    def test_09_state_changes(self):
        """Test state transitions."""
        self.book.action_set_lost()
        self.assertEqual(self.book.state, "lost")
        self.book.action_set_available()
        self.assertEqual(self.book.state, "available")
        self.book.action_set_damaged()
        self.assertEqual(self.book.state, "damaged")

    def test_10_category_complete_name(self):
        """Test category complete name computation."""
        sub_category = self.Category.create(
            {"name": "Fantasy", "parent_id": self.category_fiction.id}
        )
        self.assertEqual(sub_category.complete_name, "Fiction / Fantasy")

    def test_11_recursive_category(self):
        """Test recursive category constraint."""
        with self.assertRaises(ValidationError):
            self.category_fiction.parent_id = self.category_fiction.id