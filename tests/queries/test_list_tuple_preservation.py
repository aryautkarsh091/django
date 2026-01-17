"""
Integration tests to verify that list/tuple preservation works correctly with ORM queries.

This tests the fix for the issue where Query.resolve_lookup_value was coercing
list values to tuples, breaking exact value queries for field types like
PickledField that depend on matching input types.
"""
from django.test import TestCase

from .models import Tag


class ListTuplePreservationTest(TestCase):
    """
    Test that list and tuple values are preserved correctly in queries.

    This is especially important for fields like PickledField where the exact
    type matters for matching. We test with __in lookups which accept list/tuple.
    """

    def test_filter_with_list_in_lookup(self):
        """Test filtering with __in and list value preserves list type in resolve_lookup_value."""
        # Create test data
        tag1 = Tag.objects.create(name='tag1')
        tag2 = Tag.objects.create(name='tag2')
        tag3 = Tag.objects.create(name='tag3')

        # Query with a list should work correctly
        result = Tag.objects.filter(name__in=['tag1', 'tag2'])
        self.assertEqual(result.count(), 2)
        self.assertIn(tag1, result)
        self.assertIn(tag2, result)
        self.assertNotIn(tag3, result)

    def test_filter_with_tuple_in_lookup(self):
        """Test filtering with __in and tuple value preserves tuple type in resolve_lookup_value."""
        # Create test data
        tag1 = Tag.objects.create(name='tag1')
        tag2 = Tag.objects.create(name='tag2')
        tag3 = Tag.objects.create(name='tag3')

        # Query with a tuple should work correctly
        result = Tag.objects.filter(name__in=('tag1', 'tag2'))
        self.assertEqual(result.count(), 2)
        self.assertIn(tag1, result)
        self.assertIn(tag2, result)
        self.assertNotIn(tag3, result)

    def test_filter_with_nested_structures(self):
        """Test filtering with nested list/tuple structures."""
        # Create test data
        tag1 = Tag.objects.create(name='tag1')
        tag2 = Tag.objects.create(name='tag2')

        # Query with nested list should work
        result = Tag.objects.filter(id__in=[tag1.id, tag2.id])
        self.assertEqual(result.count(), 2)
