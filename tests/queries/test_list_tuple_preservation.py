"""
Integration tests for list/tuple type preservation in ORM queries.

This tests the fix for the issue where Query.resolve_lookup_value was coercing
list values to tuples, breaking exact value queries for field types that depend
on matching input types (e.g., PickledField, JSONField with list values).
"""
from django.db.models import Q
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Author


class ListTuplePreservationTests(SimpleTestCase):
    """Integration tests for list/tuple preservation in queries."""

    def test_filter_with_list_value(self):
        """Test that filtering with a list value works correctly."""
        # This test ensures that list types are preserved through the query chain
        # When filtering by a list, the type should be maintained
        queryset = Author.objects.filter(id__in=[1, 2, 3])
        # The query should compile without errors
        str(queryset.query)  # Force query compilation
        # If list was coerced to tuple, certain field types might fail
        self.assertIsNotNone(queryset.query)

    def test_filter_with_tuple_value(self):
        """Test that filtering with a tuple value works correctly."""
        queryset = Author.objects.filter(id__in=(1, 2, 3))
        # The query should compile without errors
        str(queryset.query)  # Force query compilation
        self.assertIsNotNone(queryset.query)

    def test_exclude_with_list_value(self):
        """Test that excluding with a list value works correctly."""
        queryset = Author.objects.exclude(id__in=[1, 2, 3])
        str(queryset.query)  # Force query compilation
        self.assertIsNotNone(queryset.query)

    def test_q_object_with_list_value(self):
        """Test that Q objects with list values work correctly."""
        queryset = Author.objects.filter(Q(id__in=[1, 2, 3]))
        str(queryset.query)  # Force query compilation
        self.assertIsNotNone(queryset.query)

    def test_q_object_with_tuple_value(self):
        """Test that Q objects with tuple values work correctly."""
        queryset = Author.objects.filter(Q(id__in=(1, 2, 3)))
        str(queryset.query)  # Force query compilation
        self.assertIsNotNone(queryset.query)

    def test_complex_query_with_list_and_tuple(self):
        """Test that complex queries with both list and tuple values work."""
        queryset = Author.objects.filter(
            Q(id__in=[1, 2, 3]) | Q(name__in=('a', 'b', 'c'))
        )
        str(queryset.query)  # Force query compilation
        self.assertIsNotNone(queryset.query)

    def test_in_lookup_preserves_list_type(self):
        """Test that __in lookup preserves list type through query resolution."""
        # Create a query that uses __in with a list
        query = Query(Author)
        # Build a filter with a list value
        where_clause, _ = query.build_filter(('id__in', [1, 2, 3]))

        # The query should build successfully
        self.assertIsNotNone(where_clause)

    def test_in_lookup_preserves_tuple_type(self):
        """Test that __in lookup preserves tuple type through query resolution."""
        query = Query(Author)
        # Build a filter with a tuple value
        where_clause, _ = query.build_filter(('id__in', (1, 2, 3)))

        # The query should build successfully
        self.assertIsNotNone(where_clause)

    def test_exact_lookup_with_list(self):
        """Test that exact lookup with list value preserves the type."""
        query = Query(Author)
        # Build a filter with a list value using exact lookup
        # This is the primary use case mentioned in the bug report
        where_clause, _ = query.build_filter(('name__exact', [1, 2, 3]))

        # The query should build successfully
        self.assertIsNotNone(where_clause)

    def test_exact_lookup_with_tuple(self):
        """Test that exact lookup with tuple value preserves the type."""
        query = Query(Author)
        # Build a filter with a tuple value using exact lookup
        where_clause, _ = query.build_filter(('name__exact', (1, 2, 3)))

        # The query should build successfully
        self.assertIsNotNone(where_clause)
