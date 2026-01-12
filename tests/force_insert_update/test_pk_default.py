"""
Test for save behavior with explicit pk when pk field has a default.
Regression test for the issue where Django 3.0+ incorrectly forces INSERT
instead of trying UPDATE when saving a model instance with an explicit pk value
and the pk field has a default.
"""
from uuid import uuid4

from django.db import IntegrityError, models, transaction
from django.test import TestCase


class SampleUUID(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)


class WithDefaultPK(models.Model):
    id = models.IntegerField(primary_key=True, default=1)
    value = models.IntegerField(default=0)


class SaveWithExplicitPKAndDefaultTests(TestCase):
    def test_save_with_explicit_pk_does_update(self):
        """
        When saving a model instance with an explicit pk value where the pk
        field has a default, Django should try UPDATE first (not force INSERT).
        """
        # Create an instance
        s0 = SampleUUID.objects.create()
        original_pk = s0.pk

        # Create a new instance with the same pk and different data
        s1 = SampleUUID(pk=original_pk, name='Test 1')
        # This should do an UPDATE, not an INSERT
        s1.save()

        # Verify only one instance exists
        self.assertEqual(SampleUUID.objects.count(), 1)

        # Verify the instance was updated
        s_updated = SampleUUID.objects.get(pk=original_pk)
        self.assertEqual(s_updated.name, 'Test 1')

    def test_save_with_explicit_pk_integer_does_update(self):
        """
        Test the same behavior with an IntegerField that has a default.
        """
        # Create an instance
        obj = WithDefaultPK.objects.create(id=5, value=10)

        # Create a new instance with the same pk
        obj2 = WithDefaultPK(id=5, value=20)
        # This should do an UPDATE, not an INSERT
        obj2.save()

        # Verify only one instance exists
        self.assertEqual(WithDefaultPK.objects.count(), 1)

        # Verify the instance was updated
        obj_updated = WithDefaultPK.objects.get(pk=5)
        self.assertEqual(obj_updated.value, 20)

    def test_save_without_explicit_pk_does_insert(self):
        """
        When saving a model instance without an explicit pk value,
        Django should still do an INSERT (normal behavior).
        """
        # Create instance without explicit pk - should use default
        s1 = SampleUUID(name='Test 1')
        s1.save()

        # Create another instance without explicit pk
        s2 = SampleUUID(name='Test 2')
        s2.save()

        # Should have two separate instances
        self.assertEqual(SampleUUID.objects.count(), 2)
        self.assertNotEqual(s1.pk, s2.pk)

    def test_loaddata_like_behavior(self):
        """
        Simulate loaddata behavior - loading fixtures with explicit pk values
        multiple times should update existing objects, not fail with IntegrityError.
        """
        # First "load"
        s1 = SampleUUID.objects.create(id=uuid4(), name='Fixture 1')
        original_pk = s1.pk

        # Second "load" of same fixture (same pk, potentially different data)
        s2 = SampleUUID(pk=original_pk, name='Fixture 1 Updated')
        s2.save()  # Should UPDATE, not INSERT

        # Verify only one instance exists
        self.assertEqual(SampleUUID.objects.count(), 1)

        # Verify the data was updated
        s_updated = SampleUUID.objects.get(pk=original_pk)
        self.assertEqual(s_updated.name, 'Fixture 1 Updated')
