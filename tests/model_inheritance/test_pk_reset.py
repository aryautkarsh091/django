"""
Test for resetting primary key on child models.
"""
from django.db import models
from django.test import TestCase


class Item(models.Model):
    uid = models.AutoField(primary_key=True, editable=False)
    f = models.BooleanField(default=False)

    def reset(self):
        self.uid = None
        self.f = False

    class Meta:
        app_label = 'model_inheritance'


class Derived(Item):
    class Meta:
        app_label = 'model_inheritance'


class DerivedWithField(Item):
    extra = models.CharField(max_length=100, default='')

    class Meta:
        app_label = 'model_inheritance'


class PrimaryKeyResetTest(TestCase):
    """
    Test that resetting a primary key on a child model works correctly
    when saving.
    """
    def test_reset_pk_on_child_model(self):
        """
        When setting pk to None on a child model instance and calling save(),
        a new instance should be created instead of overwriting the existing one.
        """
        # Create the first object
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Get the object as Item and then access as Derived
        item = Item.objects.get(pk=derived.pk)
        obj1 = item.derived

        # Reset and save - this should create a NEW object
        obj1.reset()
        obj1.save()

        # The original object should still exist with f=True
        original_obj = Item.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # A new object should have been created with f=False
        self.assertEqual(Item.objects.count(), 2)
        new_obj = Item.objects.get(pk=obj1.pk)
        self.assertFalse(new_obj.f)
        self.assertNotEqual(obj1.pk, original_pk)

    def test_reset_pk_directly_on_child(self):
        """
        Test resetting pk directly on a child instance.
        """
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Reset pk directly on the instance
        derived.uid = None
        derived.f = False
        derived.save()

        # Original should still exist
        self.assertTrue(Item.objects.filter(pk=original_pk).exists())
        original = Item.objects.get(pk=original_pk)
        self.assertTrue(original.f)

        # New instance should be created
        self.assertEqual(Item.objects.count(), 2)
        self.assertNotEqual(derived.pk, original_pk)
        self.assertFalse(derived.f)

    def test_reset_pk_with_additional_fields(self):
        """
        Test that resetting pk works when child has additional fields.
        """
        obj = DerivedWithField.objects.create(f=True, extra='original')
        original_pk = obj.pk

        # Reset and modify
        obj.uid = None
        obj.f = False
        obj.extra = 'copy'
        obj.save()

        # Both objects should exist
        self.assertEqual(Item.objects.count(), 2)
        self.assertEqual(DerivedWithField.objects.count(), 2)

        # Original unchanged
        original = DerivedWithField.objects.get(pk=original_pk)
        self.assertTrue(original.f)
        self.assertEqual(original.extra, 'original')

        # New instance created
        new_obj = DerivedWithField.objects.get(pk=obj.pk)
        self.assertFalse(new_obj.f)
        self.assertEqual(new_obj.extra, 'copy')
        self.assertNotEqual(obj.pk, original_pk)
