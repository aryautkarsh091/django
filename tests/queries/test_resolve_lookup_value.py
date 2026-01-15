"""
Tests for Query.resolve_lookup_value to ensure it preserves input iterable types.
"""
from django.db.models import F
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Author


class ResolveLookupValueTests(SimpleTestCase):
    """Test that resolve_lookup_value preserves the type of list/tuple inputs."""

    def test_resolve_lookup_value_preserves_list_type(self):
        """Test that resolve_lookup_value preserves list type."""
        query = Query(Author)
        list_value = [1, 2, 3]
        result = query.resolve_lookup_value(
            list_value, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(result, list_value)

    def test_resolve_lookup_value_preserves_tuple_type(self):
        """Test that resolve_lookup_value preserves tuple type."""
        query = Query(Author)
        tuple_value = (1, 2, 3)
        result = query.resolve_lookup_value(
            tuple_value, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, tuple_value)

    def test_resolve_lookup_value_with_expressions_in_list(self):
        """Test that resolve_lookup_value resolves expressions in a list and preserves list type."""
        query = Query(Author)
        list_value = [1, F('num'), 3]
        result = query.resolve_lookup_value(
            list_value, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], 1)
        # The F expression should be resolved
        self.assertNotIsInstance(result[1], F)
        self.assertEqual(result[2], 3)

    def test_resolve_lookup_value_with_expressions_in_tuple(self):
        """Test that resolve_lookup_value resolves expressions in a tuple and preserves tuple type."""
        query = Query(Author)
        tuple_value = (1, F('num'), 3)
        result = query.resolve_lookup_value(
            tuple_value, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], 1)
        # The F expression should be resolved
        self.assertNotIsInstance(result[1], F)
        self.assertEqual(result[2], 3)

    def test_resolve_lookup_value_empty_list(self):
        """Test that resolve_lookup_value preserves empty list type."""
        query = Query(Author)
        list_value = []
        result = query.resolve_lookup_value(
            list_value, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, list)
        self.assertEqual(result, [])

    def test_resolve_lookup_value_empty_tuple(self):
        """Test that resolve_lookup_value preserves empty tuple type."""
        query = Query(Author)
        tuple_value = ()
        result = query.resolve_lookup_value(
            tuple_value, can_reuse=None, allow_joins=True, simple_col=False
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, ())

    def test_resolve_lookup_value_non_iterable(self):
        """Test that resolve_lookup_value handles non-iterable values."""
        query = Query(Author)
        # Scalar values should pass through unchanged
        for value in [1, 'string', None, 3.14]:
            result = query.resolve_lookup_value(
                value, can_reuse=None, allow_joins=True, simple_col=False
            )
            self.assertEqual(result, value)
