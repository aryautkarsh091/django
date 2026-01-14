"""
Tests for model saving behavior when pk field has a default value.
This reproduces the issue described in the ticket where setting an explicit pk
on a model with a default pk value changes behavior in Django 3.0.
"""
from uuid import uuid4

from django.db import IntegrityError, models, transaction
from django.test import TestCase


class UUIDPKModel(models.Model):
    """Model with UUIDField as primary key with a default."""
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)


class PKDefaultBehaviorTests(TestCase):
    def test_save_with_explicit_pk_should_update(self):
        """
        When saving a model instance with an explicitly set pk value
        where the pk already exists in the database, it should UPDATE
        rather than INSERT, even if the pk field has a default.

        This is the expected behavior from Django 2.2.
        """
        # Create initial instance
        s0 = UUIDPKModel.objects.create()
        pk_value = s0.pk

        # Create a new instance with the same pk and different data
        s1 = UUIDPKModel(pk=pk_value, name='Test 1')

        # This should UPDATE the existing record, not try to INSERT
        s1.save()

        # Verify only one record exists and it was updated
        self.assertEqual(UUIDPKModel.objects.count(), 1)
        self.assertEqual(UUIDPKModel.objects.get(pk=pk_value).name, 'Test 1')

    def test_save_without_explicit_pk_should_insert(self):
        """
        When saving a model instance without an explicit pk value,
        where the pk field has a default, it should INSERT.
        """
        # Create a new instance without specifying pk
        s1 = UUIDPKModel(name='Test 1')
        s1.save()

        # Should have created a new record
        self.assertEqual(UUIDPKModel.objects.count(), 1)
        self.assertIsNotNone(s1.pk)

    def test_save_new_explicit_pk_should_insert(self):
        """
        When saving a model instance with an explicit pk value that doesn't
        exist in the database yet, it should INSERT.
        """
        new_uuid = uuid4()
        s1 = UUIDPKModel(pk=new_uuid, name='Test 1')
        s1.save()

        # Should have created a new record
        self.assertEqual(UUIDPKModel.objects.count(), 1)
        self.assertEqual(s1.pk, new_uuid)
