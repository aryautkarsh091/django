"""
Test for prefetch_related with GenericForeignKey and non-integer primary keys.
This includes UUID, CharField, etc.
"""
import uuid

from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import TestCase


class UUIDModel2(models.Model):
    """Model with UUID as primary key."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'contenttypes_tests'


class CharPKModel(models.Model):
    """Model with CharField as primary key."""
    id = models.CharField(primary_key=True, max_length=100)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'contenttypes_tests'


class GFKModel2(models.Model):
    """Model with GenericForeignKey to various models."""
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


class NonIntegerPKPrefetchTests(TestCase):
    """Test prefetch_related with non-integer primary keys."""

    def test_prefetch_related_with_uuid_pk(self):
        """Test that prefetch_related works with UUID primary keys."""
        uuid_obj = UUIDModel2.objects.create(name='Test UUID Object')
        gfk_obj = GFKModel2.objects.create(
            content_object=uuid_obj,
            name='Test GFK Object'
        )

        results = list(GFKModel2.objects.filter(id=gfk_obj.id).prefetch_related('content_object'))
        self.assertEqual(len(results), 1)
        result = results[0]

        self.assertIsNotNone(result.content_object)
        self.assertEqual(result.content_object.id, uuid_obj.id)
        self.assertEqual(result.content_object.name, 'Test UUID Object')

    def test_prefetch_related_with_char_pk(self):
        """Test that prefetch_related works with CharField primary keys."""
        char_obj = CharPKModel.objects.create(id='char-pk-1', name='Test Char PK Object')
        gfk_obj = GFKModel2.objects.create(
            content_object=char_obj,
            name='Test GFK Object'
        )

        results = list(GFKModel2.objects.filter(id=gfk_obj.id).prefetch_related('content_object'))
        self.assertEqual(len(results), 1)
        result = results[0]

        self.assertIsNotNone(result.content_object)
        self.assertEqual(result.content_object.id, char_obj.id)
        self.assertEqual(result.content_object.name, 'Test Char PK Object')

    def test_prefetch_related_mixed_pk_types(self):
        """Test prefetch_related with a mix of different PK types."""
        uuid_obj = UUIDModel2.objects.create(name='UUID Object')
        char_obj = CharPKModel.objects.create(id='char-pk-2', name='Char PK Object')

        gfk_obj1 = GFKModel2.objects.create(content_object=uuid_obj, name='GFK to UUID')
        gfk_obj2 = GFKModel2.objects.create(content_object=char_obj, name='GFK to Char')

        results = list(GFKModel2.objects.all().prefetch_related('content_object'))

        # We should have at least these 2 objects (might have more from other tests)
        uuid_gfk = next((r for r in results if r.id == gfk_obj1.id), None)
        char_gfk = next((r for r in results if r.id == gfk_obj2.id), None)

        self.assertIsNotNone(uuid_gfk)
        self.assertIsNotNone(char_gfk)

        self.assertIsNotNone(uuid_gfk.content_object)
        self.assertEqual(uuid_gfk.content_object.id, uuid_obj.id)

        self.assertIsNotNone(char_gfk.content_object)
        self.assertEqual(char_gfk.content_object.id, char_obj.id)
