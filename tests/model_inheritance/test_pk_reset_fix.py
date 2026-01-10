"""
Test for resetting primary key on child models in multi-table inheritance.

This tests the fix for the bug where setting pk=None on a child model
doesn't work correctly due to the parent pointer field not being cleared.
"""
from django.db import models
from django.test import TestCase


class ResetPKItem(models.Model):
    """Parent model with auto-incrementing PK."""
    uid = models.AutoField(primary_key=True, editable=False)
    f = models.BooleanField(default=False)

    class Meta:
        app_label = 'model_inheritance'

    def reset(self):
        """Reset the PK and fields to create a new object on save."""
        self.uid = None
        self.f = False


class ResetPKDerived(ResetPKItem):
    """Child model inheriting from ResetPKItem."""
    class Meta:
        app_label = 'model_inheritance'


class PrimaryKeyResetInheritanceTest(TestCase):
    """
    Test that resetting primary key works correctly for child models in
    multi-table inheritance scenarios.
    """

    def test_reset_pk_on_child_model_creates_new_object(self):
        """
        Resetting pk to None on a child model should allow creating a new
        object on save(), not updating the existing one.
        """
        # Create the first object
        derived = ResetPKDerived.objects.create(f=True)
        original_pk = derived.pk

        # Verify it was created
        self.assertEqual(ResetPKDerived.objects.count(), 1)
        self.assertEqual(ResetPKItem.objects.count(), 1)
        self.assertEqual(derived.f, True)

        # Get the object through parent model
        item = ResetPKItem.objects.get(pk=original_pk)

        # Access child through parent
        obj = item.resetpkderived

        # Verify we got the same object
        self.assertEqual(obj.pk, original_pk)
        self.assertEqual(obj.f, True)

        # Reset the object (sets pk to None and f to False)
        obj.reset()

        # Verify pk is now None
        self.assertIsNone(obj.uid)
        self.assertFalse(obj.f)

        # Save should create a new object (INSERT), not update the existing one
        obj.save()

        # After save, object should have a new pk (different from original)
        self.assertIsNotNone(obj.pk)
        self.assertNotEqual(obj.pk, original_pk)

        # We should now have 2 objects in the database
        self.assertEqual(ResetPKDerived.objects.count(), 2)
        self.assertEqual(ResetPKItem.objects.count(), 2)

        # The new object should have f=False
        new_obj = ResetPKDerived.objects.get(pk=obj.pk)
        self.assertFalse(new_obj.f)

        # The original object should still exist with f=True
        original_obj = ResetPKDerived.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

    def test_reset_pk_on_parent_model_works(self):
        """
        Resetting pk to None on a parent model (without inheritance) should
        create a new object on save().
        """
        # Create an item
        item = ResetPKItem.objects.create(f=True)
        original_pk = item.pk

        # Reset and save
        item.reset()
        item.save()

        # Should create a new object with a different pk
        self.assertEqual(ResetPKItem.objects.count(), 2)
        self.assertIsNotNone(item.pk)
        self.assertNotEqual(item.pk, original_pk)

        # New object should have f=False
        self.assertFalse(item.f)

        # Original object should still exist
        original = ResetPKItem.objects.get(pk=original_pk)
        self.assertTrue(original.f)

    def test_normal_child_creation_still_works(self):
        """
        Verify that normal child object creation still works after the fix.
        """
        # Create a new child object normally
        obj = ResetPKDerived(f=True)
        obj.save()

        # Should be created successfully
        self.assertIsNotNone(obj.pk)
        self.assertEqual(ResetPKDerived.objects.count(), 1)

        # Verify the parent record was also created
        self.assertEqual(ResetPKItem.objects.count(), 1)

        # Verify we can access the parent
        parent = ResetPKItem.objects.get(pk=obj.pk)
        self.assertEqual(parent.f, True)
