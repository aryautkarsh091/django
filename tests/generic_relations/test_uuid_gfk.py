"""
Test for prefetch_related with GenericForeignKey to models with UUID primary keys.
Reproduces the bug where prefetch_related returns None for GFK fields when
the related model uses a UUID primary key.
"""
import uuid

from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import TestCase


class UUIDModel(models.Model):
    """Model with UUID as primary key"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'generic_relations'


class GFKModel(models.Model):
    """Model with GenericForeignKey pointing to any model"""
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.CharField(max_length=255)  # CharField to store UUID as string
    content_object = GenericForeignKey('content_type', 'object_id')
    description = models.CharField(max_length=100)

    class Meta:
        app_label = 'generic_relations'


class UUIDGenericForeignKeyTests(TestCase):
    """Tests for GenericForeignKey with UUID primary keys"""

    def test_prefetch_related_uuid_gfk(self):
        """
        Test that prefetch_related works correctly when a GenericForeignKey
        points to a model with a UUID primary key.
        """
        # Create a model instance with UUID pk
        uuid_obj = UUIDModel.objects.create(name='Test Object')

        # Create a GFK model pointing to it
        gfk_obj = GFKModel.objects.create(
            content_object=uuid_obj,
            description='Points to UUID model'
        )

        # Fetch with prefetch_related
        result = GFKModel.objects.prefetch_related('content_object').get(pk=gfk_obj.pk)

        # The content_object should not be None
        self.assertIsNotNone(result.content_object)
        self.assertEqual(result.content_object.id, uuid_obj.id)
        self.assertEqual(result.content_object.name, 'Test Object')

    def test_prefetch_related_uuid_gfk_multiple(self):
        """
        Test that prefetch_related works with multiple GFK objects pointing
        to UUID primary key models.
        """
        # Create multiple UUID model instances
        uuid_obj1 = UUIDModel.objects.create(name='Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='Object 2')
        uuid_obj3 = UUIDModel.objects.create(name='Object 3')

        # Create GFK models pointing to them
        gfk1 = GFKModel.objects.create(content_object=uuid_obj1, description='Points to 1')
        gfk2 = GFKModel.objects.create(content_object=uuid_obj2, description='Points to 2')
        gfk3 = GFKModel.objects.create(content_object=uuid_obj3, description='Points to 3')

        # Fetch all with prefetch_related
        results = list(GFKModel.objects.prefetch_related('content_object').order_by('description'))

        # All content_objects should be properly loaded
        self.assertEqual(len(results), 3)
        self.assertIsNotNone(results[0].content_object)
        self.assertIsNotNone(results[1].content_object)
        self.assertIsNotNone(results[2].content_object)

        self.assertEqual(results[0].content_object.name, 'Object 1')
        self.assertEqual(results[1].content_object.name, 'Object 2')
        self.assertEqual(results[2].content_object.name, 'Object 3')

    def test_prefetch_related_uuid_gfk_with_queries(self):
        """
        Test that prefetch_related reduces queries when fetching GFK to UUID models.
        """
        # Create UUID model instances
        uuid_obj1 = UUIDModel.objects.create(name='Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='Object 2')

        # Create GFK models pointing to them
        GFKModel.objects.create(content_object=uuid_obj1, description='Points to 1')
        GFKModel.objects.create(content_object=uuid_obj2, description='Points to 2')

        # Without prefetch_related, accessing content_object should cause additional queries
        with self.assertNumQueries(1):
            results = list(GFKModel.objects.all())

        # Accessing content_object will cause more queries
        with self.assertNumQueries(2):
            _ = [r.content_object for r in results]

        # With prefetch_related, should only need 2 queries total (1 for GFKModel, 1 for UUIDModel)
        with self.assertNumQueries(2):
            results = list(GFKModel.objects.prefetch_related('content_object'))
            # Access all content_objects - should use cached data
            content_objects = [r.content_object for r in results]

        # Verify they're all loaded correctly
        self.assertEqual(len(content_objects), 2)
        self.assertIsNotNone(content_objects[0])
        self.assertIsNotNone(content_objects[1])
