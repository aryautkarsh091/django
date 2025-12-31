"""
Test for resetting primary key on child models with multi-table inheritance.
This test reproduces the exact issue described in the bug report.
"""
from django.db import models
from django.test import TestCase


class Item(models.Model):
    """Test model similar to the bug report."""
    f = models.BooleanField(default=False)

    def reset(self):
        self.pk = None
        self.f = False


class Derived(Item):
    """Child of Item for testing nested inheritance."""
    pass


class DetailedPrimaryKeyResetTest(TestCase):
    """
    Test case that reproduces the exact scenario from the bug report:
    Resetting primary key on a child model in multi-table inheritance.
    """

    def test_reset_method_on_child_model(self):
        """
        Test that calling a reset() method on a child model works correctly.
        This reproduces the bug from the issue description.
        """
        # Create the first object with f=True
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Get it through the parent and cast back to child
        item = Item.objects.get(pk=derived.pk)
        obj1 = item.derived

        # Reset the object using the reset() method
        obj1.reset()
        obj1.save()

        # The first object should still exist with f=True
        original_obj = Derived.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # A new object should have been created with f=False
        self.assertIsNotNone(obj1.pk)
        self.assertNotEqual(obj1.pk, original_pk)
        self.assertFalse(obj1.f)

        # Both objects should exist
        self.assertEqual(Derived.objects.count(), 2)
        self.assertEqual(Item.objects.count(), 2)
