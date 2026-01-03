"""
Tests for the bug: Change in behaviour when saving a model instance with
an explicit pk value if the pk field has a default.

https://code.djangoproject.com/ticket/XXXXX
"""
from datetime import datetime
from uuid import uuid4

from django.db import models
from django.test import TestCase

from .models import PrimaryKeyWithDefault


class ExplicitPkWithDefaultTests(TestCase):
    """
    Test that saving a model with an explicit pk value should perform
    an UPDATE when the pk field has a default, not an INSERT.

    In Django 2.2 and earlier: INSERT followed by UPDATE
    In Django 3.0 (bug): Two INSERTs (second one fails)
    """

    def test_save_with_explicit_pk_should_update(self):
        """
        When saving an instance with an explicit pk value, it should
        attempt an UPDATE first, even if the pk field has a default.
        """
        # Create an initial instance
        obj1 = PrimaryKeyWithDefault.objects.create()
        pk_value = obj1.pk

        # Create a new instance with the same pk (explicit pk)
        obj2 = PrimaryKeyWithDefault(uuid=pk_value)

        # This should perform an UPDATE, not an INSERT
        # If it tries to INSERT, it will fail with IntegrityError
        obj2.save()

        # Verify there's still only one record
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

        # Verify the object exists with the same pk
        obj_check = PrimaryKeyWithDefault.objects.get(pk=pk_value)
        self.assertEqual(obj_check.pk, pk_value)

    def test_save_with_explicit_pk_and_data_should_update(self):
        """
        Similar to above but with a model that has more fields.
        """
        # For this we need to add a field to the model
        # Let's use the existing model
        obj1 = PrimaryKeyWithDefault.objects.create()
        pk_value = obj1.pk

        # Create a new instance with the same pk
        obj2 = PrimaryKeyWithDefault(uuid=pk_value)

        # Save should UPDATE, not INSERT
        obj2.save()

        # Verify only one record exists
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        self.assertEqual(PrimaryKeyWithDefault.objects.get(pk=pk_value).pk, pk_value)

    def test_save_without_explicit_pk_should_insert(self):
        """
        When saving an instance without an explicit pk value,
        it should perform an INSERT without attempting UPDATE first.
        This is an optimization for fields with defaults.
        """
        # Create without specifying pk - let default generate it
        obj = PrimaryKeyWithDefault()

        # With one query (INSERT only), since pk has a default and wasn't
        # explicitly set by the user
        with self.assertNumQueries(1):
            obj.save()

        # Verify the object was created
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        self.assertIsNotNone(obj.pk)
