"""
Test for resetting primary key on child models in multi-table inheritance.
"""
import uuid

from django.db import models
from django.test import TestCase


class Item(models.Model):
    uid = models.AutoField(primary_key=True, editable=False)
    f = models.BooleanField(default=False)

    class Meta:
        app_label = 'model_inheritance'

    def reset(self):
        self.uid = None
        self.f = False


class Derived(Item):
    class Meta:
        app_label = 'model_inheritance'


class ItemUUID(models.Model):
    uid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    f = models.BooleanField(default=False)

    class Meta:
        app_label = 'model_inheritance'

    def reset(self):
        self.uid = None
        self.f = False


class DerivedUUID(ItemUUID):
    class Meta:
        app_label = 'model_inheritance'


class ResetPrimaryKeyTestCase(TestCase):
    """Test that resetting primary key to None works for child models."""

    def test_reset_pk_on_child_model(self):
        """
        Resetting the primary key on a child model should allow creating
        a new object instead of updating the existing one.
        """
        # Create the first object
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Get the object through the parent model and cast to child
        item = Item.objects.get(pk=derived.pk)
        obj1 = item.derived

        # Reset the primary key and other fields
        obj1.reset()

        # Save should create a new object, not update the existing one
        obj1.save()

        # After save, obj1 should have a different pk
        self.assertIsNotNone(obj1.pk)
        self.assertNotEqual(obj1.pk, original_pk)

        # The original object should still exist with f=True
        original_obj = Derived.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # The new object should have f=False
        new_obj = Derived.objects.get(pk=obj1.pk)
        self.assertFalse(new_obj.f)

        # There should be 2 objects total
        self.assertEqual(Derived.objects.count(), 2)

    def test_reset_pk_directly(self):
        """
        Test resetting PK directly on an instance without going through
        parent model retrieval.
        """
        # Create the first object
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Reset the primary key directly
        derived.uid = None
        derived.f = False

        # Save should create a new object
        derived.save()

        # After save, derived should have a different pk
        self.assertIsNotNone(derived.pk)
        self.assertNotEqual(derived.pk, original_pk)

        # The original object should still exist
        self.assertTrue(Derived.objects.filter(pk=original_pk).exists())

        # There should be 2 objects total
        self.assertEqual(Derived.objects.count(), 2)

    def test_reset_pk_on_child_model_uuid(self):
        """
        Resetting the UUID primary key on a child model should allow creating
        a new object instead of updating the existing one.
        """
        # Create the first object
        derived = DerivedUUID.objects.create(f=True)
        original_pk = derived.pk

        # Get the object through the parent model and cast to child
        item = ItemUUID.objects.get(pk=derived.pk)
        obj1 = item.deriveduuid

        # Reset the primary key and other fields
        obj1.reset()

        # Save should create a new object, not update the existing one
        obj1.save()

        # After save, obj1 should have a different pk
        self.assertIsNotNone(obj1.pk)
        self.assertNotEqual(obj1.pk, original_pk)

        # The original object should still exist with f=True
        original_obj = DerivedUUID.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # The new object should have f=False
        new_obj = DerivedUUID.objects.get(pk=obj1.pk)
        self.assertFalse(new_obj.f)

        # There should be 2 objects total
        self.assertEqual(DerivedUUID.objects.count(), 2)
