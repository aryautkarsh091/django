"""Comprehensive tests for primary key reset functionality on child models."""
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
    extra_field = models.CharField(max_length=100, default='')

    class Meta:
        app_label = 'model_inheritance'


class PKResetComprehensiveTests(TestCase):
    """
    Comprehensive tests to ensure resetting primary keys works correctly
    in various scenarios with model inheritance.
    """

    def test_reset_pk_on_child_creates_new_object(self):
        """Test that resetting pk to None on child model creates a new object."""
        # Create initial object
        derived = Derived.objects.create(f=True)
        initial_pk = derived.pk

        # Reset and save
        derived.uid = None
        derived.f = False
        derived.save()

        # Should have a new pk
        self.assertIsNotNone(derived.pk)
        self.assertNotEqual(derived.pk, initial_pk)

        # Should have two objects total
        self.assertEqual(Item.objects.count(), 2)
        self.assertEqual(Derived.objects.count(), 2)

        # Original should still exist with f=True
        original = Item.objects.get(pk=initial_pk)
        self.assertTrue(original.f)

    def test_reset_pk_via_reset_method(self):
        """Test the exact scenario from the bug report."""
        # Create the first object
        derived = Derived.objects.create(f=True)
        initial_pk = derived.pk

        # Get as Item and convert to Derived (simulating the bug scenario)
        item = Item.objects.get(pk=initial_pk)
        obj1 = item.derived

        # Reset using the reset method
        obj1.reset()
        obj1.save()

        # Original should still have f=True
        original = Item.objects.get(pk=initial_pk)
        self.assertTrue(original.f, "Original object should still have f=True")

        # New object should have different pk and f=False
        self.assertNotEqual(obj1.pk, initial_pk)
        self.assertFalse(obj1.f)

    def test_reset_pk_with_additional_fields(self):
        """Test pk reset on child model with additional fields."""
        # Create initial object
        obj = DerivedWithField.objects.create(f=True, extra_field='original')
        initial_pk = obj.pk

        # Reset pk and modify fields
        obj.uid = None
        obj.f = False
        obj.extra_field = 'new'
        obj.save()

        # Should have new pk
        self.assertNotEqual(obj.pk, initial_pk)

        # Original should still exist unchanged
        original = DerivedWithField.objects.get(pk=initial_pk)
        self.assertTrue(original.f)
        self.assertEqual(original.extra_field, 'original')

        # New object should have new values
        self.assertFalse(obj.f)
        self.assertEqual(obj.extra_field, 'new')

    def test_multiple_pk_resets(self):
        """Test multiple sequential pk resets."""
        # Create initial object
        derived = Derived.objects.create(f=True)
        pk1 = derived.pk

        # First reset
        derived.uid = None
        derived.f = False
        derived.save()
        pk2 = derived.pk

        # Second reset
        derived.uid = None
        derived.save()
        pk3 = derived.pk

        # All pks should be different
        self.assertNotEqual(pk1, pk2)
        self.assertNotEqual(pk2, pk3)
        self.assertNotEqual(pk1, pk3)

        # Should have 3 objects
        self.assertEqual(Derived.objects.count(), 3)

    def test_normal_save_after_pk_reset(self):
        """Test that normal saves work after a pk reset."""
        # Create and reset
        derived = Derived.objects.create(f=True)
        derived.uid = None
        derived.save()
        new_pk = derived.pk

        # Now do a normal update
        derived.f = True
        derived.save()

        # Should still have same pk (update, not insert)
        self.assertEqual(derived.pk, new_pk)

        # Should still have 2 objects total
        self.assertEqual(Derived.objects.count(), 2)

    def test_fresh_object_with_explicit_pk(self):
        """Test that setting pk on a fresh object still works."""
        # Create object with explicit pk
        derived = Derived(uid=100, f=True)
        derived.save()

        # Should have the explicit pk
        self.assertEqual(derived.pk, 100)

        # Should be able to retrieve it
        retrieved = Derived.objects.get(pk=100)
        self.assertTrue(retrieved.f)
