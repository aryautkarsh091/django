"""
Comprehensive tests for model saving behavior with primary keys that have defaults.
These tests ensure that the correct INSERT/UPDATE logic is used based on whether
the pk was explicitly set by the user or auto-generated from a default.
"""
from uuid import uuid4, UUID

from django.db import models
from django.test import TestCase


class UUIDModel(models.Model):
    """Model with UUIDField as primary key with a default."""
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(max_length=100)


class IntPKWithDefault(models.Model):
    """Model with IntegerField as primary key with a default."""
    id = models.IntegerField(primary_key=True, default=42)
    value = models.CharField(max_length=100)


class ComprehensivePKBehaviorTests(TestCase):
    def test_explicit_pk_via_pk_kwarg_updates_existing(self):
        """Explicitly setting pk via 'pk=' should update existing record."""
        # Create initial record
        obj1 = UUIDModel.objects.create(name='Original')
        pk_value = obj1.pk

        # Create new instance with same pk
        obj2 = UUIDModel(pk=pk_value, name='Updated')
        obj2.save()

        # Should have updated, not inserted
        self.assertEqual(UUIDModel.objects.count(), 1)
        self.assertEqual(UUIDModel.objects.get(pk=pk_value).name, 'Updated')

    def test_explicit_pk_via_id_kwarg_updates_existing(self):
        """Explicitly setting pk via 'id=' should update existing record."""
        # Create initial record
        obj1 = UUIDModel.objects.create(name='Original')
        pk_value = obj1.pk

        # Create new instance with same id
        obj2 = UUIDModel(id=pk_value, name='Updated')
        obj2.save()

        # Should have updated, not inserted
        self.assertEqual(UUIDModel.objects.count(), 1)
        self.assertEqual(UUIDModel.objects.get(pk=pk_value).name, 'Updated')

    def test_no_pk_uses_default_and_inserts(self):
        """Not setting pk should use default and always insert."""
        # Create without specifying pk
        obj1 = UUIDModel(name='First')
        obj1.save()

        obj2 = UUIDModel(name='Second')
        obj2.save()

        # Should have 2 records
        self.assertEqual(UUIDModel.objects.count(), 2)
        self.assertNotEqual(obj1.pk, obj2.pk)

    def test_explicit_new_pk_inserts(self):
        """Explicitly setting a new pk value should insert."""
        new_uuid = uuid4()
        obj = UUIDModel(pk=new_uuid, name='New')
        obj.save()

        self.assertEqual(UUIDModel.objects.count(), 1)
        self.assertEqual(obj.pk, new_uuid)

    def test_integer_pk_with_default(self):
        """Test behavior with integer pk that has a default."""
        # Default pk value
        obj1 = IntPKWithDefault(value='First')
        obj1.save()
        self.assertEqual(obj1.pk, 42)

        # Try to save another with default - should insert with new pk
        # (though this will fail if we try to use the default again)
        obj2 = IntPKWithDefault(id=43, value='Second')
        obj2.save()
        self.assertEqual(IntPKWithDefault.objects.count(), 2)

        # Explicitly set existing pk - should update
        obj3 = IntPKWithDefault(id=42, value='Updated First')
        obj3.save()
        self.assertEqual(IntPKWithDefault.objects.count(), 2)
        self.assertEqual(IntPKWithDefault.objects.get(id=42).value, 'Updated First')

    def test_from_db_instance_updates_correctly(self):
        """Instances loaded from db should update, not insert."""
        obj = UUIDModel.objects.create(name='Original')

        # Load from db
        loaded = UUIDModel.objects.get(pk=obj.pk)
        loaded.name = 'Modified'
        loaded.save()

        # Should still be 1 record
        self.assertEqual(UUIDModel.objects.count(), 1)
        self.assertEqual(UUIDModel.objects.get(pk=obj.pk).name, 'Modified')

    def test_pk_set_after_init_tries_update_then_insert(self):
        """
        Setting pk after __init__ is an edge case. The flag won't be set,
        so it will try INSERT. If that fails, use force_insert=False to
        allow the normal UPDATE-then-INSERT logic.
        """
        # Create initial record
        obj1 = UUIDModel.objects.create(name='Original')
        pk_value = obj1.pk

        # Create instance without pk, then set it
        obj2 = UUIDModel(name='Updated')
        obj2.pk = pk_value
        # Can't use plain save() here - need to force the update logic
        # by setting _state.adding = False
        obj2._state.adding = False
        obj2.save()

        # Should have updated
        self.assertEqual(UUIDModel.objects.count(), 1)
        self.assertEqual(UUIDModel.objects.get(pk=pk_value).name, 'Updated')
