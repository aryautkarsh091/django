"""
Test prefetch_related with GenericForeignKey to models with UUID primary keys.
"""
from django.test import TestCase

from .models import TaggedItemWithUUID, UUIDItem


class UUIDGFKPrefetchRelatedTests(TestCase):
    """Test prefetch_related with GFK to UUID primary key models."""

    def test_prefetch_related_with_uuid_pk(self):
        """Test that prefetch_related works with GFK to UUID primary key models."""
        # Create an item with UUID primary key
        item = UUIDItem.objects.create(name='Test Item')

        # Create a tagged item pointing to it via GFK
        tagged = TaggedItemWithUUID.objects.create(
            tag='test-tag',
            content_object=item
        )

        # Verify the object_id is stored as a string representation of UUID
        # The CharField stores the UUID pk value

        # Test prefetch_related - this is where the bug occurs
        with self.assertNumQueries(2):  # One for TaggedItem, one for related objects
            tags = list(TaggedItemWithUUID.objects.prefetch_related('content_object'))

        # The bug causes content_object to be None instead of the actual item
        self.assertIsNotNone(tags[0].content_object,
                           "content_object should not be None when using prefetch_related with UUID pk")
        self.assertEqual(tags[0].content_object.id, item.id)
        self.assertEqual(tags[0].content_object.name, 'Test Item')

    def test_prefetch_related_multiple_uuid_objects(self):
        """Test prefetch_related with multiple objects with UUID primary keys."""
        # Create multiple items
        item1 = UUIDItem.objects.create(name='Item 1')
        item2 = UUIDItem.objects.create(name='Item 2')
        item3 = UUIDItem.objects.create(name='Item 3')

        # Create tagged items for each
        TaggedItemWithUUID.objects.create(tag='tag1', content_object=item1)
        TaggedItemWithUUID.objects.create(tag='tag2', content_object=item2)
        TaggedItemWithUUID.objects.create(tag='tag3', content_object=item3)

        # Prefetch all
        tags = list(TaggedItemWithUUID.objects.prefetch_related('content_object').order_by('tag'))

        # Verify all objects are correctly prefetched
        self.assertEqual(len(tags), 3)
        self.assertIsNotNone(tags[0].content_object)
        self.assertIsNotNone(tags[1].content_object)
        self.assertIsNotNone(tags[2].content_object)

        self.assertEqual(tags[0].content_object.name, 'Item 1')
        self.assertEqual(tags[1].content_object.name, 'Item 2')
        self.assertEqual(tags[2].content_object.name, 'Item 3')

    def test_prefetch_related_with_none_values(self):
        """Test prefetch_related with NULL content_object values."""
        # Create an item
        item = UUIDItem.objects.create(name='Item')

        # Create tagged items, one with content_object, one without
        TaggedItemWithUUID.objects.create(tag='tag1', content_object=item)
        TaggedItemWithUUID.objects.create(tag='tag2', content_object=None)

        # Prefetch all
        tags = list(TaggedItemWithUUID.objects.prefetch_related('content_object').order_by('tag'))

        # Verify objects are correctly prefetched, including None
        self.assertEqual(len(tags), 2)
        self.assertIsNotNone(tags[0].content_object)
        self.assertEqual(tags[0].content_object.name, 'Item')
        self.assertIsNone(tags[1].content_object)
