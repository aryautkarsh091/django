"""
Test for resolve_lookup_value to ensure it preserves input iterable types.
This addresses the issue where list values are incorrectly coerced to tuples.
"""
from django.db.models import F
from django.db.models.sql import Query
from django.test import SimpleTestCase

from .models import Author


class ResolveLookupValueTests(SimpleTestCase):
    """Test that resolve_lookup_value preserves input iterable types."""

    def test_resolve_lookup_value_preserves_list_type(self):
        """Test that a list input remains a list after resolution."""
        query = Query(Author)

        # Test with a simple list
        input_list = [1, 2, 3]
        result = query.resolve_lookup_value(
            input_list, can_reuse=None, allow_joins=True, simple_col=False
        )

        # The result should be a list, not a tuple
        self.assertIsInstance(result, list, f"Expected list but got {type(result)}")
        self.assertEqual(result, input_list)

    def test_resolve_lookup_value_preserves_tuple_type(self):
        """Test that a tuple input remains a tuple after resolution."""
        query = Query(Author)

        # Test with a tuple
        input_tuple = (1, 2, 3)
        result = query.resolve_lookup_value(
            input_tuple, can_reuse=None, allow_joins=True, simple_col=False
        )

        # The result should be a tuple
        self.assertIsInstance(result, tuple, f"Expected tuple but got {type(result)}")
        self.assertEqual(result, input_tuple)

    def test_resolve_lookup_value_with_nested_expressions_in_list(self):
        """Test that type preservation works with nested expressions in a list."""
        query = Query(Author)

        # Test with a list containing F expressions
        input_list = [F('name'), 'value', 3]
        result = query.resolve_lookup_value(
            input_list, can_reuse=None, allow_joins=True, simple_col=False
        )

        # The result should still be a list
        self.assertIsInstance(result, list, f"Expected list but got {type(result)}")
        self.assertEqual(len(result), len(input_list))

    def test_resolve_lookup_value_with_nested_expressions_in_tuple(self):
        """Test that type preservation works with nested expressions in a tuple."""
        query = Query(Author)

        # Test with a tuple containing F expressions
        input_tuple = (F('name'), 'value', 3)
        result = query.resolve_lookup_value(
            input_tuple, can_reuse=None, allow_joins=True, simple_col=False
        )

        # The result should still be a tuple
        self.assertIsInstance(result, tuple, f"Expected tuple but got {type(result)}")
        self.assertEqual(len(result), len(input_tuple))
