"""
Integration tests to demonstrate that list and tuple values are preserved
in ORM queries, which is important for field types like PickledField.
"""
from django.test import TestCase

from .models import Tag


class ListTupleLookupTests(TestCase):
    """Test that list and tuple values work correctly in lookups."""

    @classmethod
    def setUpTestData(cls):
        cls.tag1 = Tag.objects.create(name='tag1')
        cls.tag2 = Tag.objects.create(name='tag2')
        cls.tag3 = Tag.objects.create(name='tag3')

    def test_in_lookup_with_list(self):
        """Test __in lookup works with list values."""
        # Using a list for __in lookup
        tags = Tag.objects.filter(name__in=['tag1', 'tag2'])
        self.assertEqual(tags.count(), 2)
        self.assertIn(self.tag1, tags)
        self.assertIn(self.tag2, tags)

    def test_in_lookup_with_tuple(self):
        """Test __in lookup works with tuple values."""
        # Using a tuple for __in lookup
        tags = Tag.objects.filter(name__in=('tag1', 'tag2'))
        self.assertEqual(tags.count(), 2)
        self.assertIn(self.tag1, tags)
        self.assertIn(self.tag2, tags)

    def test_pk_in_lookup_with_list(self):
        """Test __in lookup on pk with list values."""
        # Using a list for __in lookup on pk
        tags = Tag.objects.filter(pk__in=[self.tag1.pk, self.tag2.pk])
        self.assertEqual(tags.count(), 2)

    def test_pk_in_lookup_with_tuple(self):
        """Test __in lookup on pk with tuple values."""
        # Using a tuple for __in lookup on pk
        tags = Tag.objects.filter(pk__in=(self.tag1.pk, self.tag2.pk))
        self.assertEqual(tags.count(), 2)
