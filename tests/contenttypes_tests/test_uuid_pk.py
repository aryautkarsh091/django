"""
Tests for GenericForeignKey with non-integer primary keys (UUID, CharField, etc.)

These tests ensure that prefetch_related works correctly when GenericForeignKey
points to models with non-integer primary keys. The issue was that the
get_prefetch_queryset method was using get_prep_value instead of to_python for
matching, which caused type mismatches when comparing string representations
with Python objects (e.g., UUID objects).
"""
import uuid

from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import TestCase


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'contenttypes_tests'


class CharPKModel(models.Model):
    id = models.CharField(primary_key=True, max_length=100)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'contenttypes_tests'


class UUIDModelWithReverseGFK(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    tags = GenericRelation('UUIDTag', content_type_field='content_type', object_id_field='object_id')

    class Meta:
        app_label = 'contenttypes_tests'


class UUIDTag(models.Model):
    tag = models.CharField(max_length=100)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name='+')
    object_id = models.CharField(max_length=255)
    content_object = GenericForeignKey('content_type', 'object_id')

    class Meta:
        app_label = 'contenttypes_tests'


class GFKToUUID(models.Model):
    name = models.CharField(max_length=100)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )
    object_id = models.CharField(max_length=255)
    content_object = GenericForeignKey('content_type', 'object_id')

    class Meta:
        app_label = 'contenttypes_tests'


class GenericForeignKeyUUIDTests(TestCase):
    """
    Tests for GenericForeignKey when pointing to models with UUID primary keys.
    """

    def test_prefetch_related_with_uuid_pk(self):
        """
        Test that prefetch_related works correctly when the related model
        has a UUID primary key.
        """
        # Create a model with UUID pk
        uuid_obj = UUIDModel.objects.create(name="Test UUID Object")

        # Create GFK pointing to it
        gfk_obj = GFKToUUID.objects.create(
            name="GFK Object",
            content_object=uuid_obj
        )

        # Test that access without prefetch works
        gfk_without_prefetch = GFKToUUID.objects.get(pk=gfk_obj.pk)
        self.assertEqual(gfk_without_prefetch.content_object, uuid_obj)
        self.assertEqual(gfk_without_prefetch.content_object.name, "Test UUID Object")

        # Test that prefetch_related works correctly
        gfk_with_prefetch = GFKToUUID.objects.prefetch_related('content_object').get(pk=gfk_obj.pk)
        self.assertIsNotNone(gfk_with_prefetch.content_object)
        self.assertEqual(gfk_with_prefetch.content_object, uuid_obj)
        self.assertEqual(gfk_with_prefetch.content_object.name, "Test UUID Object")

    def test_prefetch_related_multiple_objects_with_uuid_pk(self):
        """
        Test prefetch_related with multiple objects pointing to UUID pk models.
        """
        # Create multiple models with UUID pks
        uuid_obj1 = UUIDModel.objects.create(name="UUID Object 1")
        uuid_obj2 = UUIDModel.objects.create(name="UUID Object 2")

        # Create multiple GFKs
        gfk1 = GFKToUUID.objects.create(name="GFK 1", content_object=uuid_obj1)
        gfk2 = GFKToUUID.objects.create(name="GFK 2", content_object=uuid_obj2)
        gfk3 = GFKToUUID.objects.create(name="GFK 3", content_object=uuid_obj1)

        # Test prefetch_related
        gfks = list(GFKToUUID.objects.all().prefetch_related('content_object'))

        # Verify all content_objects are correctly retrieved
        self.assertEqual(len(gfks), 3)
        for gfk in gfks:
            self.assertIsNotNone(gfk.content_object)
            self.assertIsInstance(gfk.content_object, UUIDModel)

        # Verify specific objects
        gfk1_fetched = [g for g in gfks if g.pk == gfk1.pk][0]
        self.assertEqual(gfk1_fetched.content_object.name, "UUID Object 1")

        gfk2_fetched = [g for g in gfks if g.pk == gfk2.pk][0]
        self.assertEqual(gfk2_fetched.content_object.name, "UUID Object 2")

        gfk3_fetched = [g for g in gfks if g.pk == gfk3.pk][0]
        self.assertEqual(gfk3_fetched.content_object.name, "UUID Object 1")

    def test_prefetch_related_with_char_pk(self):
        """
        Test that prefetch_related works with CharField primary keys.
        This ensures the fix for UUID also works for other non-integer PKs.
        """
        # Create a model with CharField pk
        char_obj = CharPKModel.objects.create(id="custom-id-123", name="Char PK Object")

        # Create GFK pointing to it
        gfk_obj = GFKToUUID.objects.create(
            name="GFK to Char",
            content_object=char_obj
        )

        # Test without prefetch
        gfk_without_prefetch = GFKToUUID.objects.get(pk=gfk_obj.pk)
        self.assertEqual(gfk_without_prefetch.content_object, char_obj)

        # Test with prefetch
        gfk_with_prefetch = GFKToUUID.objects.prefetch_related('content_object').get(pk=gfk_obj.pk)
        self.assertIsNotNone(gfk_with_prefetch.content_object)
        self.assertEqual(gfk_with_prefetch.content_object, char_obj)
        self.assertEqual(gfk_with_prefetch.content_object.name, "Char PK Object")

    def test_generic_relation_prefetch_with_uuid_pk(self):
        """
        Test that prefetch_related works in the reverse direction
        (from UUID model to related objects via GenericRelation).
        """
        # Create UUID models
        uuid_obj1 = UUIDModelWithReverseGFK.objects.create(name="UUID Object 1")
        uuid_obj2 = UUIDModelWithReverseGFK.objects.create(name="UUID Object 2")

        # Create tags pointing to the UUID models
        tag1 = UUIDTag.objects.create(tag="tag1", content_object=uuid_obj1)
        tag2 = UUIDTag.objects.create(tag="tag2", content_object=uuid_obj1)
        tag3 = UUIDTag.objects.create(tag="tag3", content_object=uuid_obj2)

        # Test prefetch_related on GenericRelation
        uuid_objs = UUIDModelWithReverseGFK.objects.all().prefetch_related('tags')

        # Convert to list to execute query
        uuid_objs_list = list(uuid_objs)

        # Verify all objects and their tags are properly fetched
        obj1 = [obj for obj in uuid_objs_list if obj.pk == uuid_obj1.pk][0]
        obj1_tags = list(obj1.tags.all())
        self.assertEqual(len(obj1_tags), 2)
        self.assertIn(tag1, obj1_tags)
        self.assertIn(tag2, obj1_tags)

        obj2 = [obj for obj in uuid_objs_list if obj.pk == uuid_obj2.pk][0]
        obj2_tags = list(obj2.tags.all())
        self.assertEqual(len(obj2_tags), 1)
        self.assertIn(tag3, obj2_tags)
