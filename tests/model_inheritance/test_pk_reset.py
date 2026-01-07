"""Test case to reproduce the primary key reset bug for child models."""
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


class PKResetTestCase(TestCase):
    """
    Test that resetting the primary key to None on a child model
    creates a new object on save() instead of updating the existing one.
    """

    def test_reset_pk_on_child_model(self):
        """Test that setting pk to None on a child model creates a new object."""
        # Create the first object
        derived = Derived.objects.create(f=True)
        initial_pk = derived.pk

        # Get the object as Item and convert back to Derived
        item = Item.objects.get(pk=initial_pk)
        obj1 = item.derived

        # Reset and save - this should create a NEW object, not update the existing one
        obj1.reset()
        obj1.save()

        # The pk should have changed (new object was created)
        self.assertNotEqual(obj1.pk, initial_pk,
                           "A new object should have been created with a different pk")

        # Both objects should exist in the database
        self.assertEqual(Item.objects.count(), 2,
                        "Two objects should exist after reset and save")

        # The original object should still have f=True
        original = Item.objects.get(pk=initial_pk)
        self.assertTrue(original.f,
                       "Original object should still have f=True")

        # The new object should have f=False
        self.assertFalse(obj1.f,
                        "New object should have f=False")
