"""
Test that Query.resolve_lookup_value preserves the input iterable type.

This is a regression test for the issue where resolve_lookup_value
was coercing list values to tuples, breaking exact value queries for
field types like PickledField that depend on matching input types.
"""
from django.db.models import Q
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Author


class ResolveLoookupValueTests(SimpleTestCase):
    """Test Query.resolve_lookup_value preserves iterable types."""

    def test_resolve_lookup_value_preserves_list_type(self):
        """resolve_lookup_value should return a list when given a list."""
        query = Query(Author)
        input_list = [1, 2, 3]
        result = query.resolve_lookup_value(
            input_list, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(result, [1, 2, 3])

    def test_resolve_lookup_value_preserves_tuple_type(self):
        """resolve_lookup_value should return a tuple when given a tuple."""
        query = Query(Author)
        input_tuple = (1, 2, 3)
        result = query.resolve_lookup_value(
            input_tuple, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, (1, 2, 3))

    def test_resolve_lookup_value_non_iterable(self):
        """resolve_lookup_value should return non-iterables unchanged."""
        query = Query(Author)
        result = query.resolve_lookup_value(
            42, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertEqual(result, 42)

    def test_resolve_lookup_value_string(self):
        """resolve_lookup_value should not process strings as iterables."""
        query = Query(Author)
        result = query.resolve_lookup_value(
            "test", can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertEqual(result, "test")
