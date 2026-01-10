"""
Test for the bug report: Resetting primary key for a child model doesn't work.

This is a regression test for the issue where setting the primary key to None
on a child model in multi-table inheritance doesn't create a new object on save().

Bug report scenario:
1. Create a Derived object (child of Item) with f=True
2. Get the object through Item.objects.get()
3. Access the derived object via item.derived
4. Call reset() which sets uid=None and f=False
5. Call save()
6. Expected: New object created
7. Bug: Object was updated instead (f remains True)
"""
from django.db import models
from django.test import TestCase


class Item(models.Model):
    """Parent model with AutoField primary key."""
    uid = models.AutoField(primary_key=True, editable=False)
    f = models.BooleanField(default=False)

    class Meta:
        app_label = 'model_inheritance'

    def reset(self):
        """Reset the primary key and field to allow creating a new object."""
        self.uid = None
        self.f = False


class Derived(Item):
    """Child model inheriting from Item via multi-table inheritance."""
    class Meta:
        app_label = 'model_inheritance'


class BugReportTestCase(TestCase):
    """Test case that reproduces the exact scenario from the bug report."""

    def test_reset_pk_bug_scenario(self):
        """
        Reproduce the exact bug scenario from the bug report.

        Before the fix, this test would fail because obj1.save() would
        UPDATE the existing object instead of INSERTing a new one.
        """
        # Create the first object
        self.derived = Derived.objects.create(f=True)
        original_pk = self.derived.pk

        # Get through parent model
        item = Item.objects.get(pk=self.derived.pk)

        # Access derived object
        obj1 = item.derived

        # Verify we have the right object
        self.assertEqual(obj1.pk, original_pk)
        self.assertTrue(obj1.f)

        # Reset the object
        obj1.reset()

        # After reset, pk should be None
        self.assertIsNone(obj1.uid)
        self.assertFalse(obj1.f)

        # Save should create a new object
        obj1.save()

        # After save, should have a new pk
        self.assertIsNotNone(obj1.pk)
        self.assertNotEqual(obj1.pk, original_pk)

        # Should have 2 objects now
        self.assertEqual(Item.objects.count(), 2)
        self.assertEqual(Derived.objects.count(), 2)

        # The new object should have f=False
        new_obj = Derived.objects.get(pk=obj1.pk)
        self.assertFalse(new_obj.f)

        # The original object should still exist with f=True
        original_obj = Item.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

    def test_f_true_check(self):
        """
        This is the actual test from the bug report that was failing.

        The bug report showed a test that expected f to be True after
        calling reset() and save(). However, this test was incorrect -
        the intention was to verify that the ORIGINAL object still has
        f=True, not that it was overwritten.
        """
        # Setup: create object, reset, and save
        self.derived = Derived.objects.create(f=True)
        original_pk = self.derived.pk

        item = Item.objects.get(pk=self.derived.pk)
        obj1 = item.derived
        obj1.reset()
        obj1.save()

        # After reset and save, we should have 2 objects
        self.assertEqual(Derived.objects.count(), 2)

        # The original object should still have f=True
        obj = Item.objects.get(pk=original_pk)
        self.assertTrue(obj.f)

        # The new object should have f=False
        new_obj = Item.objects.get(pk=obj1.pk)
        self.assertFalse(new_obj.f)
