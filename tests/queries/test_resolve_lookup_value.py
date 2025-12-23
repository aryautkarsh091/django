"""
Tests for Query.resolve_lookup_value() to ensure iterable type preservation.

This test module ensures that resolve_lookup_value preserves the input
iterable type (list vs tuple) which is important for field types that
depend on exact type matching, such as PickledField.

Relates to issue where changes in #30687 caused list values to be coerced
to tuples, breaking exact value queries for certain field types.
"""
from django.db.models import F
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Article


class ResolveLookuValueTests(SimpleTestCase):
    """Test that resolve_lookup_value preserves input iterable types."""

    def test_list_type_preserved(self):
        """resolve_lookup_value should preserve list type."""
        query = Query(Article)
        test_list = [1, 2, 3]
        result = query.resolve_lookup_value(test_list, None, True, False)

        self.assertIsInstance(result, list)
        self.assertEqual(result, test_list)
        self.assertIs(type(result), list)

    def test_tuple_type_preserved(self):
        """resolve_lookup_value should preserve tuple type."""
        query = Query(Article)
        test_tuple = (1, 2, 3)
        result = query.resolve_lookup_value(test_tuple, None, True, False)

        self.assertIsInstance(result, tuple)
        self.assertEqual(result, test_tuple)
        self.assertIs(type(result), tuple)

    def test_empty_list_preserved(self):
        """resolve_lookup_value should preserve empty list type."""
        query = Query(Article)
        test_list = []
        result = query.resolve_lookup_value(test_list, None, True, False)

        self.assertIsInstance(result, list)
        self.assertEqual(result, test_list)

    def test_empty_tuple_preserved(self):
        """resolve_lookup_value should preserve empty tuple type."""
        query = Query(Article)
        test_tuple = ()
        result = query.resolve_lookup_value(test_tuple, None, True, False)

        self.assertIsInstance(result, tuple)
        self.assertEqual(result, test_tuple)

    def test_list_with_expressions_preserved(self):
        """resolve_lookup_value should preserve list type even with expressions."""
        query = Query(Article)
        test_list = [F('id'), 2, 3]
        result = query.resolve_lookup_value(test_list, None, True, False)

        self.assertIsInstance(result, list)
        self.assertIs(type(result), list)
        self.assertEqual(len(result), 3)

    def test_tuple_with_expressions_preserved(self):
        """resolve_lookup_value should preserve tuple type even with expressions."""
        query = Query(Article)
        test_tuple = (F('id'), 2, 3)
        result = query.resolve_lookup_value(test_tuple, None, True, False)

        self.assertIsInstance(result, tuple)
        self.assertIs(type(result), tuple)
        self.assertEqual(len(result), 3)

    def test_nested_list_preserved(self):
        """resolve_lookup_value should preserve nested list type."""
        query = Query(Article)
        test_list = [[1, 2], [3, 4]]
        result = query.resolve_lookup_value(test_list, None, True, False)

        self.assertIsInstance(result, list)
        self.assertEqual(result, test_list)

    def test_mixed_nested_preserved(self):
        """resolve_lookup_value should preserve type with mixed nested structures."""
        query = Query(Article)
        test_list = [(1, 2), [3, 4]]
        result = query.resolve_lookup_value(test_list, None, True, False)

        self.assertIsInstance(result, list)
        self.assertIsInstance(result[0], tuple)
        self.assertIsInstance(result[1], list)
