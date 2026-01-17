"""
Test that Query.resolve_lookup_value preserves types when resolving expressions.

This ensures that the fix for list/tuple preservation also works correctly
when the iterable contains F() expressions or other resolvable expressions.
"""
from django.db.models import F
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Author


class ResolveLoookupValueWithExpressionsTests(SimpleTestCase):
    """Test Query.resolve_lookup_value with F() expressions."""

    def test_resolve_list_with_f_expression(self):
        """resolve_lookup_value should preserve list type when resolving F() expressions."""
        query = Query(Author)
        input_list = [F('num'), 2, 3]
        result = query.resolve_lookup_value(
            input_list, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 3)
        # First item should be resolved (no longer an F expression)
        self.assertNotIsInstance(result[0], F)
        # Other items should remain unchanged
        self.assertEqual(result[1], 2)
        self.assertEqual(result[2], 3)

    def test_resolve_tuple_with_f_expression(self):
        """resolve_lookup_value should preserve tuple type when resolving F() expressions."""
        query = Query(Author)
        input_tuple = (F('num'), 2, 3)
        result = query.resolve_lookup_value(
            input_tuple, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 3)
        # First item should be resolved (no longer an F expression)
        self.assertNotIsInstance(result[0], F)
        # Other items should remain unchanged
        self.assertEqual(result[1], 2)
        self.assertEqual(result[2], 3)

    def test_resolve_mixed_expressions(self):
        """resolve_lookup_value should handle mixed expressions and values."""
        query = Query(Author)
        input_list = [1, F('num'), 3, F('id')]
        result = query.resolve_lookup_value(
            input_list, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 4)
        self.assertEqual(result[0], 1)
        self.assertNotIsInstance(result[1], F)
        self.assertEqual(result[2], 3)
        self.assertNotIsInstance(result[3], F)

    def test_empty_list_preserved(self):
        """resolve_lookup_value should preserve empty list."""
        query = Query(Author)
        input_list = []
        result = query.resolve_lookup_value(
            input_list, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(result, [])

    def test_empty_tuple_preserved(self):
        """resolve_lookup_value should preserve empty tuple."""
        query = Query(Author)
        input_tuple = ()
        result = query.resolve_lookup_value(
            input_tuple, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, ())
