"""
Test that resolve_lookup_value preserves the type of iterable values.
"""
from django.db.models import F
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Tag


class ResolveLookupValueTests(SimpleTestCase):
    """Tests for Query.resolve_lookup_value method."""

    def test_preserves_list_type(self):
        """
        resolve_lookup_value should preserve list type instead of coercing to tuple.
        This is important for field types like PickledField that depend on
        matching input types.
        """
        query = Query(Tag)
        input_list = [1, 2, 3]
        result = query.resolve_lookup_value(
            input_list,
            can_reuse=None,
            allow_joins=True,
            simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(result, input_list)

    def test_preserves_tuple_type(self):
        """
        resolve_lookup_value should preserve tuple type.
        """
        query = Query(Tag)
        input_tuple = (1, 2, 3)
        result = query.resolve_lookup_value(
            input_tuple,
            can_reuse=None,
            allow_joins=True,
            simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, input_tuple)

    def test_preserves_list_with_expressions(self):
        """
        resolve_lookup_value should preserve list type even when resolving expressions.
        """
        query = Query(Tag)
        input_list = [F('name'), 1, 2]
        result = query.resolve_lookup_value(
            input_list,
            can_reuse=None,
            allow_joins=True,
            simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 3)

    def test_preserves_tuple_with_expressions(self):
        """
        resolve_lookup_value should preserve tuple type even when resolving expressions.
        """
        query = Query(Tag)
        input_tuple = (F('name'), 1, 2)
        result = query.resolve_lookup_value(
            input_tuple,
            can_reuse=None,
            allow_joins=True,
            simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 3)

    def test_nested_list_preservation(self):
        """
        resolve_lookup_value should preserve nested list structures.
        """
        query = Query(Tag)
        input_nested = [[1, 2], [3, 4]]
        result = query.resolve_lookup_value(
            input_nested,
            can_reuse=None,
            allow_joins=True,
            simple_col=False
        )
        self.assertIsInstance(result, list)
        # Inner lists should also be preserved
        self.assertIsInstance(result[0], list)
        self.assertIsInstance(result[1], list)
        self.assertEqual(result, input_nested)

    def test_non_iterable_unchanged(self):
        """
        resolve_lookup_value should return non-iterable values unchanged.
        """
        query = Query(Tag)
        for value in [1, "string", None, object()]:
            result = query.resolve_lookup_value(
                value,
                can_reuse=None,
                allow_joins=True,
                simple_col=False
            )
            self.assertEqual(result, value)
