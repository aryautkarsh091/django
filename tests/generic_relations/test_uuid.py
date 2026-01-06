"""
Tests for GenericForeignKey with UUID primary keys and prefetch_related.
"""
from django.test import TestCase

from .models import GFKWithCharObjectId, UUIDModel


class UUIDGFKPrefetchTests(TestCase):
    """Test prefetch_related with GFK pointing to UUID PK model."""

    def test_prefetch_related_with_uuid_pk(self):
        """
        Test that prefetch_related works correctly when GFK points to a model
        with UUID primary key and object_id is a CharField.
        """
        # Create a UUID model instance
        uuid_obj = UUIDModel.objects.create(name='Test UUID Object')

        # Create GFK model instances pointing to the UUID object
        gfk1 = GFKWithCharObjectId.objects.create(
            name='GFK 1',
            content_object=uuid_obj
        )
        gfk2 = GFKWithCharObjectId.objects.create(
            name='GFK 2',
            content_object=uuid_obj
        )

        # Fetch with prefetch_related - this should work properly
        results = list(GFKWithCharObjectId.objects.all().prefetch_related('content_object'))

        # The content_object should not be None
        self.assertIsNotNone(results[0].content_object, "First content_object should not be None")
        self.assertIsNotNone(results[1].content_object, "Second content_object should not be None")

        # Should be the same object
        self.assertEqual(results[0].content_object, uuid_obj)
        self.assertEqual(results[1].content_object, uuid_obj)
        self.assertEqual(results[0].content_object.name, 'Test UUID Object')
        self.assertEqual(results[1].content_object.name, 'Test UUID Object')

    def test_prefetch_related_with_multiple_uuid_objects(self):
        """
        Test prefetch_related with multiple UUID objects.
        """
        # Create multiple UUID model instances
        uuid_obj1 = UUIDModel.objects.create(name='UUID Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='UUID Object 2')

        # Create GFK model instances pointing to different UUID objects
        gfk1 = GFKWithCharObjectId.objects.create(
            name='GFK 1',
            content_object=uuid_obj1
        )
        gfk2 = GFKWithCharObjectId.objects.create(
            name='GFK 2',
            content_object=uuid_obj2
        )
        gfk3 = GFKWithCharObjectId.objects.create(
            name='GFK 3',
            content_object=uuid_obj1
        )

        # Fetch with prefetch_related
        results = list(GFKWithCharObjectId.objects.all().order_by('name').prefetch_related('content_object'))

        # All content_objects should be properly fetched
        self.assertIsNotNone(results[0].content_object)
        self.assertIsNotNone(results[1].content_object)
        self.assertIsNotNone(results[2].content_object)

        # Check the correct objects are linked
        self.assertEqual(results[0].content_object, uuid_obj1)
        self.assertEqual(results[1].content_object, uuid_obj2)
        self.assertEqual(results[2].content_object, uuid_obj1)
