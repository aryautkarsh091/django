"""Test primary key reset with UUIDField."""
import uuid
from django.db import models
from django.test import TestCase


class ItemUUID(models.Model):
    uid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    f = models.BooleanField(default=False)

    def reset(self):
        self.uid = None
        self.f = False

    class Meta:
        app_label = 'model_inheritance'


class DerivedUUID(ItemUUID):
    class Meta:
        app_label = 'model_inheritance'


class PKResetUUIDTests(TestCase):
    """Test that pk reset works with UUIDField primary keys."""

    def test_reset_uuid_pk_on_child_model(self):
        """Test resetting a UUID primary key on a child model."""
        # Create initial object
        derived = DerivedUUID.objects.create(f=True)
        initial_pk = derived.pk
        self.assertIsNotNone(initial_pk)

        # Get as parent and convert back to child
        item = ItemUUID.objects.get(pk=initial_pk)
        obj1 = item.deriveduuid

        # Reset and save
        obj1.reset()
        obj1.save()

        # Should have a new UUID pk
        self.assertIsNotNone(obj1.pk)
        self.assertNotEqual(obj1.pk, initial_pk)

        # Original should still exist with f=True
        original = ItemUUID.objects.get(pk=initial_pk)
        self.assertTrue(original.f)

        # New object should have f=False
        self.assertFalse(obj1.f)

        # Should have 2 objects total
        self.assertEqual(ItemUUID.objects.count(), 2)

    def test_reset_uuid_pk_directly(self):
        """Test resetting UUID pk directly on derived instance."""
        derived = DerivedUUID.objects.create(f=True)
        initial_pk = derived.pk

        # Reset
        derived.uid = None
        derived.f = False
        derived.save()

        # Should create new object
        self.assertNotEqual(derived.pk, initial_pk)
        self.assertEqual(DerivedUUID.objects.count(), 2)

        # Original should be unchanged
        original = DerivedUUID.objects.get(pk=initial_pk)
        self.assertTrue(original.f)
