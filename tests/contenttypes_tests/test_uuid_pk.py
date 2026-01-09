"""
Test for prefetch_related with GenericForeignKey and UUID primary keys.
"""
import uuid

from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import TestCase


class UUIDModel(models.Model):
    """Model with UUID as primary key."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'contenttypes_tests'


class GFKModel(models.Model):
    """Model with GenericForeignKey to UUIDModel."""
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        db_index=True
    )
    object_id = models.CharField(max_length=255, db_index=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'contenttypes_tests'


class UUIDPKPrefetchTests(TestCase):
    """Test prefetch_related with UUID primary keys."""

    def test_prefetch_related_with_uuid_pk(self):
        """Test that prefetch_related works with UUID primary keys."""
        # Create UUIDModel instance
        uuid_obj = UUIDModel.objects.create(name='Test UUID Object')

        # Create GFKModel instance pointing to uuid_obj
        gfk_obj = GFKModel.objects.create(
            content_object=uuid_obj,
            name='Test GFK Object'
        )

        # Refresh to ensure object_id is stored as string
        gfk_obj.refresh_from_db()

        # Verify the object_id is stored as a string representation of UUID
        self.assertIsInstance(gfk_obj.object_id, str)
        self.assertEqual(gfk_obj.object_id, str(uuid_obj.id))

        # Test prefetch_related
        results = list(GFKModel.objects.all().prefetch_related('content_object'))

        self.assertEqual(len(results), 1)
        result = results[0]

        # This should not be None - this is the bug we're fixing
        self.assertIsNotNone(result.content_object,
                            "prefetch_related should populate content_object")
        self.assertEqual(result.content_object.id, uuid_obj.id)
        self.assertEqual(result.content_object.name, 'Test UUID Object')

    def test_prefetch_related_multiple_uuid_objects(self):
        """Test prefetch_related with multiple UUID objects."""
        # Create multiple UUIDModel instances
        uuid_obj1 = UUIDModel.objects.create(name='UUID Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='UUID Object 2')
        uuid_obj3 = UUIDModel.objects.create(name='UUID Object 3')

        # Create GFKModel instances pointing to them
        gfk_obj1 = GFKModel.objects.create(content_object=uuid_obj1, name='GFK 1')
        gfk_obj2 = GFKModel.objects.create(content_object=uuid_obj2, name='GFK 2')
        gfk_obj3 = GFKModel.objects.create(content_object=uuid_obj3, name='GFK 3')

        # Test prefetch_related
        results = list(GFKModel.objects.all().prefetch_related('content_object'))

        self.assertEqual(len(results), 3)

        # Check that all content_objects are properly prefetched
        for result in results:
            self.assertIsNotNone(result.content_object,
                                "All content_objects should be prefetched")
            self.assertIsInstance(result.content_object, UUIDModel)

        # Verify the correct objects are linked
        results_by_name = {r.name: r for r in results}
        self.assertEqual(results_by_name['GFK 1'].content_object.id, uuid_obj1.id)
        self.assertEqual(results_by_name['GFK 2'].content_object.id, uuid_obj2.id)
        self.assertEqual(results_by_name['GFK 3'].content_object.id, uuid_obj3.id)
