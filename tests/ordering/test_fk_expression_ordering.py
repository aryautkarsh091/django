"""
Test for ordering by ForeignKey when the related model has expression-based ordering.

Regression test for the bug where find_ordering_name would crash when processing
a ForeignKey relation to a model with expression-based Meta.ordering.
"""

from django.db import models
from django.db.models import F
from django.db.models.expressions import OrderBy
from django.test import TestCase


class AuthorWithExpressionOrdering(models.Model):
    """Author model with expression-based ordering"""
    name = models.CharField(max_length=100)
    priority = models.IntegerField(default=0)

    class Meta:
        # Use expression-based ordering
        ordering = [F('priority').desc(), 'name']


class BookOrderedByAuthor(models.Model):
    """Book model ordered by FK to Author with expression ordering"""
    title = models.CharField(max_length=100)
    author = models.ForeignKey(AuthorWithExpressionOrdering, models.CASCADE)

    class Meta:
        # Order by FK to model with expression ordering
        ordering = ['author']


class ForeignKeyExpressionOrderingTests(TestCase):
    """Test that ordering by FK works when related model has expression ordering"""

    @classmethod
    def setUpTestData(cls):
        # Create test data
        author1 = AuthorWithExpressionOrdering.objects.create(name="Alice", priority=10)
        author2 = AuthorWithExpressionOrdering.objects.create(name="Bob", priority=5)

        BookOrderedByAuthor.objects.create(title="Book A", author=author1)
        BookOrderedByAuthor.objects.create(title="Book B", author=author2)

    def test_fk_ordering_with_related_expression_ordering(self):
        """
        Test that ordering by a FK field works when the related model has
        expression-based ordering. This is a regression test for the bug where
        find_ordering_name would crash trying to call get_order_dir() on an
        OrderBy expression.

        The expressions in the related model's ordering should be skipped
        since they can't be transparently applied through FK relationships.
        Only string field names from the related model's ordering are used.
        """
        # This should not raise an error
        queryset = BookOrderedByAuthor.objects.all()

        # Execute the query to ensure SQL is generated correctly
        list(queryset)

        # Verify we got results
        books = list(queryset)
        self.assertEqual(len(books), 2)

    def test_sql_generation_with_fk_expression_ordering(self):
        """Test that SQL is generated correctly"""
        from django.db import connection

        queryset = BookOrderedByAuthor.objects.all()
        compiler = queryset.query.get_compiler(using='default')

        # Should generate SQL without errors
        sql, params = compiler.as_sql()

        self.assertIsNotNone(sql)
        # Should have ORDER BY clause (even if expressions were skipped, string fields remain)
        self.assertIn('ORDER BY', sql.upper())

    def test_explicit_order_by_override(self):
        """Test that explicit order_by still works"""
        # Explicitly order by title
        queryset = BookOrderedByAuthor.objects.order_by('title')
        books = list(queryset)

        self.assertEqual(len(books), 2)
        self.assertEqual(books[0].title, "Book A")
        self.assertEqual(books[1].title, "Book B")
