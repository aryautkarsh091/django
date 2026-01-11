"""
Test for resetting primary key in child models.
Regression test for bug where setting pk to None in a child model doesn't work.
"""
from django.db import models
from django.test import TestCase


class Item(models.Model):
    uid = models.AutoField(primary_key=True, editable=False)
    f = models.BooleanField(default=False)

    def reset(self):
        self.pk = None
        self.f = False

    class Meta:
        app_label = 'model_inheritance'


class Derived(Item):
    class Meta:
        app_label = 'model_inheritance'


class PKResetTestCase(TestCase):
    def test_pk_reset_on_child_model(self):
        """
        Test that resetting the primary key to None on a child model
        creates a new object instead of updating the existing one.
        Regression test for ticket #29951.
        """
        # Create the first object
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Get the object through the parent model and downcast to child
        item = Item.objects.get(pk=derived.pk)
        obj1 = item.derived

        # Reset the pk and other fields
        obj1.reset()

        # Save should create a new object, not update the existing one
        obj1.save()

        # The new object should have a different pk
        self.assertIsNotNone(obj1.pk)
        self.assertNotEqual(obj1.pk, original_pk)

        # The original object should still exist with f=True
        original_obj = Item.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # The new object should have f=False
        new_obj = Item.objects.get(pk=obj1.pk)
        self.assertFalse(new_obj.f)

        # Both objects should exist
        self.assertEqual(Item.objects.count(), 2)

    def test_pk_reset_with_setattr(self):
        """
        Test setting pk to None using setattr on a child model.
        This verifies the fix works in different scenarios.
        """
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Reset using setattr instead of obj.pk = None
        setattr(derived, derived._meta.pk.attname, None)
        derived.f = False
        derived.save()

        # Should create a new object
        self.assertNotEqual(derived.pk, original_pk)
        self.assertEqual(Item.objects.count(), 2)
        self.assertEqual(Derived.objects.count(), 2)
