"""
Test case for Query.resolve_lookup_value to ensure it preserves input iterable type.

This is important for ORM field types that depend on matching input types,
such as PickledField, where [1, 2, 3] and (1, 2, 3) should be treated differently.
"""
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Author


class ResolveLookupValueTests(SimpleTestCase):
    """Test that resolve_lookup_value preserves input iterable types."""

    def test_resolve_lookup_value_preserves_list(self):
        """Test that resolve_lookup_value preserves list type."""
        query = Query(Author)
        input_list = [1, 2, 3]
        result = query.resolve_lookup_value(input_list, None, True, False)

        # The bug: result is a tuple instead of a list
        self.assertIsInstance(result, list,
            "resolve_lookup_value should preserve list type, not convert to tuple")
        self.assertEqual(result, input_list)

    def test_resolve_lookup_value_preserves_tuple(self):
        """Test that resolve_lookup_value preserves tuple type."""
        query = Query(Author)
        input_tuple = (4, 5, 6)
        result = query.resolve_lookup_value(input_tuple, None, True, False)

        self.assertIsInstance(result, tuple,
            "resolve_lookup_value should preserve tuple type")
        self.assertEqual(result, input_tuple)

    def test_resolve_lookup_value_with_expressions_in_list(self):
        """Test that resolve_lookup_value preserves list type even with expressions."""
        from django.db.models import F

        query = Query(Author)
        input_list = [1, F('num'), 3]
        result = query.resolve_lookup_value(input_list, None, True, False)

        # Should still be a list, even after resolving expressions
        self.assertIsInstance(result, list,
            "resolve_lookup_value should preserve list type when resolving expressions")

    def test_resolve_lookup_value_with_expressions_in_tuple(self):
        """Test that resolve_lookup_value preserves tuple type even with expressions."""
        from django.db.models import F

        query = Query(Author)
        input_tuple = (1, F('num'), 3)
        result = query.resolve_lookup_value(input_tuple, None, True, False)

        # Should still be a tuple
        self.assertIsInstance(result, tuple,
            "resolve_lookup_value should preserve tuple type when resolving expressions")

    def test_resolve_lookup_value_empty_list(self):
        """Test that resolve_lookup_value preserves empty list type."""
        query = Query(Author)
        input_list = []
        result = query.resolve_lookup_value(input_list, None, True, False)

        self.assertIsInstance(result, list,
            "resolve_lookup_value should preserve empty list type")
        self.assertEqual(result, input_list)

    def test_resolve_lookup_value_empty_tuple(self):
        """Test that resolve_lookup_value preserves empty tuple type."""
        query = Query(Author)
        input_tuple = ()
        result = query.resolve_lookup_value(input_tuple, None, True, False)

        self.assertIsInstance(result, tuple,
            "resolve_lookup_value should preserve empty tuple type")
        self.assertEqual(result, input_tuple)

    def test_resolve_lookup_value_mixed_expressions(self):
        """Test with mixed expressions and plain values."""
        from django.db.models import F, Value

        query = Query(Author)

        # Test list with mixed content
        input_list = [Value(1), 2, F('num')]
        result = query.resolve_lookup_value(input_list, None, True, False)
        self.assertIsInstance(result, list,
            "resolve_lookup_value should preserve list type with mixed expressions")
        self.assertEqual(len(result), 3)

        # Test tuple with mixed content
        input_tuple = (Value(1), 2, F('num'))
        result = query.resolve_lookup_value(input_tuple, None, True, False)
        self.assertIsInstance(result, tuple,
            "resolve_lookup_value should preserve tuple type with mixed expressions")
        self.assertEqual(len(result), 3)
