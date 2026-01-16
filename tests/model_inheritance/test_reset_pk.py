"""
Test case for resetting primary key on child models.
"""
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


class ResetPKTestCase(TestCase):
    """
    Test that resetting a primary key on a child model works correctly.

    When setting pk to None on a child model and calling save(), a new object
    should be created rather than updating the existing object.
    """

    def test_reset_pk_creates_new_object(self):
        """Test that resetting pk to None creates a new object."""
        # Create the first derived object
        derived1 = Derived.objects.create(f=True)
        pk1 = derived1.pk

        # Get it back through the parent class
        item = Item.objects.get(pk=pk1)
        obj = item.derived

        # Reset and save - should create a new object
        obj.reset()
        obj.save()
        pk2 = obj.pk

        # Should have created a new object (different pk)
        self.assertIsNotNone(pk2)
        self.assertNotEqual(pk1, pk2)

        # First object should still exist with f=True
        obj1 = Item.objects.get(pk=pk1)
        self.assertTrue(obj1.f)

        # Second object should have f=False
        obj2 = Item.objects.get(pk=pk2)
        self.assertFalse(obj2.f)

        # Should have 2 objects total
        self.assertEqual(Item.objects.count(), 2)

    def test_reset_pk_on_parent_model(self):
        """Test that resetting pk works on parent model too."""
        # Create an item directly
        item1 = Item.objects.create(f=True)
        pk1 = item1.pk

        # Reset and save
        item1.uid = None
        item1.f = False
        item1.save()
        pk2 = item1.pk

        # Should have created a new object (different pk)
        self.assertIsNotNone(pk2)
        self.assertNotEqual(pk1, pk2)

        # First object should still exist with f=True
        obj1 = Item.objects.get(pk=pk1)
        self.assertTrue(obj1.f)

        # Second object should have f=False
        obj2 = Item.objects.get(pk=pk2)
        self.assertFalse(obj2.f)

        # Should have 2 objects total
        self.assertEqual(Item.objects.count(), 2)

    def test_reset_pk_directly_on_derived_instance(self):
        """Test resetting pk directly on Derived instance (not through parent)."""
        # Create a derived object
        obj1 = Derived.objects.create(f=True)
        pk1 = obj1.pk

        # Reset pk through the parent's pk attribute and save
        obj1.uid = None
        obj1.f = False
        obj1.save()
        pk2 = obj1.pk

        # Should have created a new object
        self.assertIsNotNone(pk2)
        self.assertNotEqual(pk1, pk2)

        # Verify both objects exist
        self.assertEqual(Derived.objects.count(), 2)
        self.assertTrue(Derived.objects.get(pk=pk1).f)
        self.assertFalse(Derived.objects.get(pk=pk2).f)

    def test_update_still_works(self):
        """Test that normal updates (without resetting pk) still work."""
        # Create a derived object
        obj = Derived.objects.create(f=True)
        pk = obj.pk

        # Update without resetting pk
        obj.f = False
        obj.save()

        # Should still have the same pk
        self.assertEqual(obj.pk, pk)

        # Should have updated the value
        self.assertFalse(Derived.objects.get(pk=pk).f)

        # Should still have only 1 object
        self.assertEqual(Derived.objects.count(), 1)
