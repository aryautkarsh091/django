"""
Edge case tests for primary key reset on child models.
"""
from django.db import models
from django.test import TestCase


class EdgeCaseItem(models.Model):
    """Parent model for edge case testing."""
    uid = models.AutoField(primary_key=True, editable=False)
    f = models.BooleanField(default=False)

    class Meta:
        app_label = 'model_inheritance'


class EdgeCaseDerived(EdgeCaseItem):
    """Child model for edge case testing."""
    extra_field = models.CharField(max_length=100, default='')

    class Meta:
        app_label = 'model_inheritance'


class PrimaryKeyResetEdgeCasesTest(TestCase):
    """Test edge cases for primary key reset functionality."""

    def test_reset_pk_multiple_times(self):
        """Test resetting pk multiple times creates multiple objects."""
        obj = EdgeCaseDerived.objects.create(f=True, extra_field='first')
        first_pk = obj.pk

        # Reset and save - creates second object
        obj.uid = None
        obj.f = False
        obj.extra_field = 'second'
        obj.save()
        second_pk = obj.pk

        # Reset and save again - creates third object
        obj.uid = None
        obj.extra_field = 'third'
        obj.save()
        third_pk = obj.pk

        # Should have 3 distinct objects
        self.assertEqual(EdgeCaseDerived.objects.count(), 3)
        self.assertNotEqual(first_pk, second_pk)
        self.assertNotEqual(second_pk, third_pk)
        self.assertNotEqual(first_pk, third_pk)

        # Verify each object has correct values
        first = EdgeCaseDerived.objects.get(pk=first_pk)
        second = EdgeCaseDerived.objects.get(pk=second_pk)
        third = EdgeCaseDerived.objects.get(pk=third_pk)

        self.assertTrue(first.f)
        self.assertEqual(first.extra_field, 'first')
        self.assertFalse(second.f)
        self.assertEqual(second.extra_field, 'second')
        self.assertFalse(third.f)
        self.assertEqual(third.extra_field, 'third')

    def test_create_new_child_without_pk(self):
        """Test that creating a new child object without setting pk works."""
        # This should work exactly as before the fix
        obj = EdgeCaseDerived(f=True, extra_field='test')
        obj.save()

        self.assertIsNotNone(obj.pk)
        self.assertEqual(EdgeCaseDerived.objects.count(), 1)

        # Verify the object was saved correctly
        saved_obj = EdgeCaseDerived.objects.get(pk=obj.pk)
        self.assertTrue(saved_obj.f)
        self.assertEqual(saved_obj.extra_field, 'test')

    def test_update_existing_child_normal_save(self):
        """Test that normal update of existing child object still works."""
        obj = EdgeCaseDerived.objects.create(f=True, extra_field='original')
        original_pk = obj.pk

        # Normal update (without resetting pk)
        obj.f = False
        obj.extra_field = 'updated'
        obj.save()

        # Should still be the same object
        self.assertEqual(obj.pk, original_pk)
        self.assertEqual(EdgeCaseDerived.objects.count(), 1)

        # Verify the update worked
        updated_obj = EdgeCaseDerived.objects.get(pk=original_pk)
        self.assertFalse(updated_obj.f)
        self.assertEqual(updated_obj.extra_field, 'updated')

    def test_reset_pk_on_newly_created_instance(self):
        """Test resetting pk on a brand new instance before first save."""
        # Create instance without saving
        obj = EdgeCaseDerived(f=True, extra_field='test')

        # Reset pk (which is already None for new instance)
        obj.uid = None

        # Save should work normally
        obj.save()

        self.assertIsNotNone(obj.pk)
        self.assertEqual(EdgeCaseDerived.objects.count(), 1)

    def test_reset_parent_pk_on_child_via_parent_accessor(self):
        """Test resetting parent pk when accessed through parent model."""
        derived = EdgeCaseDerived.objects.create(f=True, extra_field='test')
        original_pk = derived.pk

        # Access through parent model
        parent = EdgeCaseItem.objects.get(pk=original_pk)

        # Reset parent pk directly
        parent.uid = None
        parent.f = False
        parent.save()

        # Should create a new parent record
        self.assertIsNotNone(parent.pk)
        self.assertNotEqual(parent.pk, original_pk)

        # Should have 2 parent records
        self.assertEqual(EdgeCaseItem.objects.count(), 2)

        # But still only 1 derived record (the child wasn't saved)
        self.assertEqual(EdgeCaseDerived.objects.count(), 1)
