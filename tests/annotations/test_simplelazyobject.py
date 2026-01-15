"""
Tests for SimpleLazyObject with nested subquery annotations.
Regression test for issue with SimpleLazyObject in querysets after commit 3543129822.
"""
from datetime import datetime, time

from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Author, Book, Publisher, Store


class SimpleLazyObjectAnnotationTestCase(TestCase):
    """Test that SimpleLazyObject works with nested subquery annotations."""

    @classmethod
    def setUpTestData(cls):
        cls.author1 = Author.objects.create(name="Author 1", age=30)
        cls.author2 = Author.objects.create(name="Author 2", age=40)

        cls.publisher1 = Publisher.objects.create(name="Publisher 1", num_awards=5)
        cls.publisher2 = Publisher.objects.create(name="Publisher 2", num_awards=3)

        cls.store1 = Store.objects.create(
            name="Store 1",
            original_opening=datetime(2020, 1, 1, 10, 0, 0),
            friday_night_closing=time(22, 0, 0)
        )
        cls.store2 = Store.objects.create(
            name="Store 2",
            original_opening=datetime(2020, 2, 1, 10, 0, 0),
            friday_night_closing=time(23, 0, 0)
        )

        cls.book1 = Book.objects.create(
            isbn="123456789",
            name="Book 1",
            pages=100,
            rating=4.5,
            price=10.0,
            contact=cls.author1,
            publisher=cls.publisher1,
            pubdate="2020-01-01"
        )
        cls.book2 = Book.objects.create(
            isbn="987654321",
            name="Book 2",
            pages=200,
            rating=4.0,
            price=20.0,
            contact=cls.author2,
            publisher=cls.publisher2,
            pubdate="2020-02-01"
        )

        cls.store1.books.add(cls.book1)
        cls.store2.books.add(cls.book2)

    def test_simplelazyobject_with_nested_subquery(self):
        """
        Test that SimpleLazyObject can be used in a queryset filter
        with nested subquery annotations. This reproduces the bug from
        the issue report.
        """
        # Create a nested subquery annotation similar to the bug report
        author_subquery = (
            Book.objects.filter(store__pk=OuterRef("pk"))
            .annotate(
                author_from_publisher=Subquery(
                    Publisher.objects.filter(book__store__pk=OuterRef(OuterRef("pk")))
                    .values("book__contact")[:1]
                )
            )
            .values("author_from_publisher")[:1]
        )

        # Use SimpleLazyObject for the author pk (as would happen with request.user.pk)
        # When filtering on an IntegerField annotation, we need to pass the pk value
        lazy_author_pk = SimpleLazyObject(lambda: self.author1.pk)

        # This should not raise TypeError: int() argument must be a string,
        # a bytes-like object or a number, not 'SimpleLazyObject'
        result = Store.objects.annotate(
            author_id=Subquery(author_subquery)
        ).filter(author_id=lazy_author_pk)

        # Should be able to evaluate the queryset
        list(result)

    def test_simplelazyobject_with_basic_subquery(self):
        """
        Test that SimpleLazyObject works with a basic subquery annotation.
        """
        # Create a basic subquery to get author pk from books
        author_subquery = (
            Book.objects.filter(store__pk=OuterRef("pk"))
            .values("contact")[:1]
        )

        # Use SimpleLazyObject for the author pk
        lazy_author_pk = SimpleLazyObject(lambda: self.author1.pk)

        # This should not raise TypeError
        result = Store.objects.annotate(
            author_id=Subquery(author_subquery)
        ).filter(author_id=lazy_author_pk)

        # Should be able to evaluate the queryset
        list(result)

    def test_simplelazyobject_with_pk(self):
        """
        Test that SimpleLazyObject with an integer value works.
        """
        # Use SimpleLazyObject for an integer (author pk)
        lazy_author_id = SimpleLazyObject(lambda: self.author1.pk)

        # Create a basic subquery to get author from books
        author_subquery = (
            Book.objects.filter(store__pk=OuterRef("pk"))
            .values("contact")[:1]
        )

        # This should not raise TypeError
        result = Store.objects.annotate(
            author_id=Subquery(author_subquery)
        ).filter(author_id=lazy_author_id)

        # Should be able to evaluate the queryset
        list(result)

    def test_simplelazyobject_regular_filter(self):
        """
        Test that SimpleLazyObject works with regular filters (no subquery).
        """
        lazy_author = SimpleLazyObject(lambda: self.author1)

        # This should work fine without subquery
        result = Book.objects.filter(contact=lazy_author)

        self.assertEqual(len(list(result)), 1)
        self.assertEqual(result[0].name, "Book 1")
