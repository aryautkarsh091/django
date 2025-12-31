"""
Tests for GenericForeignKey with UUID primary keys.
"""
from django.test import TestCase

from .models import GFKWithUUIDModel, UUIDModel


class GenericForeignKeyUUIDTests(TestCase):
    """Test GenericForeignKey with models that have UUID as primary key."""

    def test_prefetch_related_with_uuid_pk(self):
        """
        Test that prefetch_related works correctly when the related model
        has a UUID primary key.
        """
        # Create a model with UUID primary key
        uuid_obj = UUIDModel.objects.create(name='Test Object')

        # Create a GFK model that points to it
        gfk_obj = GFKWithUUIDModel.objects.create(content_object=uuid_obj)

        # Fetch with prefetch_related
        result = GFKWithUUIDModel.objects.prefetch_related('content_object').get(pk=gfk_obj.pk)

        # This should NOT be None
        self.assertIsNotNone(result.content_object)
        self.assertEqual(result.content_object.name, 'Test Object')
        self.assertEqual(result.content_object.pk, uuid_obj.pk)

    def test_prefetch_related_with_multiple_uuid_objects(self):
        """
        Test that prefetch_related works correctly with multiple objects
        when the related models have UUID primary keys.
        """
        # Create multiple models with UUID primary keys
        uuid_obj1 = UUIDModel.objects.create(name='Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='Object 2')
        uuid_obj3 = UUIDModel.objects.create(name='Object 3')

        # Create GFK models that point to them
        gfk1 = GFKWithUUIDModel.objects.create(content_object=uuid_obj1)
        gfk2 = GFKWithUUIDModel.objects.create(content_object=uuid_obj2)
        gfk3 = GFKWithUUIDModel.objects.create(content_object=uuid_obj3)

        # Fetch all with prefetch_related
        results = list(GFKWithUUIDModel.objects.prefetch_related('content_object').all())

        # All content_objects should be properly fetched
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertIsNotNone(result.content_object)
            self.assertIn(result.content_object.name, ['Object 1', 'Object 2', 'Object 3'])
