"""
Test for prefetch_related with GenericForeignKey to models with UUID primary key.

This tests the fix for the bug where prefetch_related was not working correctly
when a GenericForeignKey pointed to a model with a UUID primary key.
"""
import uuid

from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import TestCase


class UUIDModel(models.Model):
    """Model with UUID as primary key (like Foo in the bug report)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'generic_relations'


class GFKModel(models.Model):
    """Model with GenericForeignKey that can point to UUIDModel (like Bar in the bug report)."""
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, db_index=True)
    object_id = models.CharField(max_length=255, db_index=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    label = models.CharField(max_length=100)

    class Meta:
        app_label = 'generic_relations'


class UUIDGFKPrefetchTests(TestCase):
    """
    Test that prefetch_related works correctly with GenericForeignKey
    when the related model uses UUID as primary key.

    This reproduces the bug reported where using prefetch_related on a
    GenericForeignKey that points to a model with UUID primary key would
    return None for the related object instead of the actual object.
    """

    def test_prefetch_gfk_with_uuid_pk(self):
        """
        prefetch_related should correctly fetch related objects when the
        related model has a UUID primary key.
        """
        # Create a model with UUID pk
        uuid_obj = UUIDModel.objects.create(name='Test Object')

        # Create a GFK that points to it
        ct = ContentType.objects.get_for_model(UUIDModel)
        gfk_obj = GFKModel.objects.create(
            content_type=ct,
            object_id=str(uuid_obj.id),
            label='Test GFK'
        )

        # Test without prefetch_related - this should work
        gfk_obj_fetched = GFKModel.objects.get(pk=gfk_obj.pk)
        self.assertEqual(gfk_obj_fetched.content_object, uuid_obj)

        # Test with prefetch_related - this is where the bug occurs
        gfk_objs = GFKModel.objects.all().prefetch_related('content_object')
        self.assertEqual(len(gfk_objs), 1)

        # This assertion should pass but fails due to the bug
        self.assertIsNotNone(gfk_objs[0].content_object)
        self.assertEqual(gfk_objs[0].content_object, uuid_obj)

    def test_prefetch_gfk_multiple_with_uuid_pk(self):
        """
        Test prefetch_related with multiple GFK objects pointing to UUID models.
        """
        # Create multiple models with UUID pk
        uuid_obj1 = UUIDModel.objects.create(name='Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='Object 2')
        uuid_obj3 = UUIDModel.objects.create(name='Object 3')

        ct = ContentType.objects.get_for_model(UUIDModel)

        # Create GFKs pointing to them
        GFKModel.objects.create(
            content_type=ct,
            object_id=str(uuid_obj1.id),
            label='GFK 1'
        )
        GFKModel.objects.create(
            content_type=ct,
            object_id=str(uuid_obj2.id),
            label='GFK 2'
        )
        GFKModel.objects.create(
            content_type=ct,
            object_id=str(uuid_obj3.id),
            label='GFK 3'
        )

        # Prefetch all content objects
        gfk_objs = list(GFKModel.objects.all().prefetch_related('content_object'))

        # All should have their content objects populated
        self.assertEqual(len(gfk_objs), 3)
        for gfk_obj in gfk_objs:
            self.assertIsNotNone(gfk_obj.content_object)
            self.assertIsInstance(gfk_obj.content_object, UUIDModel)

    def test_prefetch_gfk_uuid_efficiency(self):
        """
        Test that prefetch_related is efficient and doesn't cause N+1 queries
        when the related model has a UUID primary key.
        """
        # Create multiple models with UUID pk
        uuid_objs = [UUIDModel.objects.create(name=f'Object {i}') for i in range(5)]

        ct = ContentType.objects.get_for_model(UUIDModel)

        # Create GFKs pointing to them
        for i, uuid_obj in enumerate(uuid_objs):
            GFKModel.objects.create(
                content_type=ct,
                object_id=str(uuid_obj.id),
                label=f'GFK {i}'
            )

        # Without prefetch_related, accessing content_object causes a query per object
        with self.assertNumQueries(6):  # 1 for GFKModel + 5 for each content_object
            gfk_objs = list(GFKModel.objects.all())
            for gfk_obj in gfk_objs:
                _ = gfk_obj.content_object

        # With prefetch_related, it should only take 2 queries
        with self.assertNumQueries(2):  # 1 for GFKModel + 1 for UUIDModel
            gfk_objs = list(GFKModel.objects.all().prefetch_related('content_object'))
            for gfk_obj in gfk_objs:
                # Accessing content_object should not trigger additional queries
                self.assertIsNotNone(gfk_obj.content_object)
                self.assertIsInstance(gfk_obj.content_object, UUIDModel)
