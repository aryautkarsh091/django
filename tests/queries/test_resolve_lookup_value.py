"""
Tests for Query.resolve_lookup_value to ensure it preserves input iterable types.

This addresses the issue where resolve_lookup_value was coercing list values
to tuples, breaking exact value queries for field types like PickledField that
depend on matching input types (see ticket #30687).
"""
from django.db.models import F
from django.db.models.sql.query import Query
from django.test import SimpleTestCase

from .models import Author


class ResolveLoopupValueTests(SimpleTestCase):
    """Test that Query.resolve_lookup_value preserves input types."""

    def test_preserves_list_type(self):
        """Test that list input type is preserved."""
        query = Query(Author)
        list_value = [1, 2, 3]
        resolved = query.resolve_lookup_value(
            list_value, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, list)
        self.assertEqual(resolved, [1, 2, 3])

    def test_preserves_tuple_type(self):
        """Test that tuple input type is preserved."""
        query = Query(Author)
        tuple_value = (1, 2, 3)
        resolved = query.resolve_lookup_value(
            tuple_value, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, tuple)
        self.assertEqual(resolved, (1, 2, 3))

    def test_list_with_f_expression(self):
        """Test that list containing F expressions preserves list type."""
        query = Query(Author)
        list_with_f = [1, F('num'), 3]
        resolved = query.resolve_lookup_value(
            list_with_f, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, list)
        self.assertEqual(len(resolved), 3)
        # The F expression should be resolved
        self.assertNotIsInstance(resolved[1], F)

    def test_tuple_with_f_expression(self):
        """Test that tuple containing F expressions preserves tuple type."""
        query = Query(Author)
        tuple_with_f = (1, F('num'), 3)
        resolved = query.resolve_lookup_value(
            tuple_with_f, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, tuple)
        self.assertEqual(len(resolved), 3)
        # The F expression should be resolved
        self.assertNotIsInstance(resolved[1], F)

    def test_empty_list(self):
        """Test that empty list is preserved."""
        query = Query(Author)
        list_value = []
        resolved = query.resolve_lookup_value(
            list_value, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, list)
        self.assertEqual(resolved, [])

    def test_empty_tuple(self):
        """Test that empty tuple is preserved."""
        query = Query(Author)
        tuple_value = ()
        resolved = query.resolve_lookup_value(
            tuple_value, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, tuple)
        self.assertEqual(resolved, ())

    def test_non_iterable_unchanged(self):
        """Test that non-iterable values are returned unchanged."""
        query = Query(Author)
        value = 42
        resolved = query.resolve_lookup_value(
            value, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertEqual(resolved, 42)
        self.assertIsInstance(resolved, int)

    def test_nested_list(self):
        """Test that nested list preserves outer list type."""
        query = Query(Author)
        nested_list = [[1, 2], [3, 4]]
        resolved = query.resolve_lookup_value(
            nested_list, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, list)
        self.assertEqual(len(resolved), 2)

    def test_list_with_mixed_content(self):
        """Test list with strings and integers preserves list type."""
        query = Query(Author)
        list_value = ['a', 1, 'b', 2]
        resolved = query.resolve_lookup_value(
            list_value, can_reuse=None, allow_joins=True, simple_col=False
        )

        self.assertIsInstance(resolved, list)
        self.assertEqual(resolved, ['a', 1, 'b', 2])
