"""
Test for issue where saving a model instance with an explicit pk value
fails when the pk field has a default.
"""
from django.test import TestCase

from .models import PrimaryKeyWithDefault


class ExplicitPKWithDefaultTest(TestCase):
    """
    Tests for the behavior when saving a model instance with an explicit pk
    value when the pk field has a default.
    """

    def test_save_with_explicit_pk_should_update(self):
        """
        When a model with a primary key that has a default is saved with an
        explicit pk value that already exists in the database, it should
        UPDATE the existing record, not attempt to INSERT.
        """
        # Create an initial object
        s0 = PrimaryKeyWithDefault.objects.create()
        original_uuid = s0.uuid

        # Create a new instance with the same pk
        s1 = PrimaryKeyWithDefault(uuid=s0.uuid)

        # This should perform an UPDATE, not an INSERT
        # In Django 2.2 and earlier, this worked correctly
        # In Django 3.0+, this incorrectly attempts an INSERT and fails
        s1.save()

        # Verify that we still have only one object
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

        # Verify the object exists with the same UUID
        obj = PrimaryKeyWithDefault.objects.get(uuid=original_uuid)
        self.assertEqual(obj.uuid, original_uuid)

    def test_save_without_explicit_pk_should_insert(self):
        """
        When a model with a primary key that has a default is saved without
        an explicit pk value, it should INSERT a new record with a generated pk.
        """
        # Create an object without specifying the pk
        obj = PrimaryKeyWithDefault()

        # This should perform an INSERT with a generated UUID
        obj.save()

        # Verify the object was created with a UUID
        self.assertIsNotNone(obj.uuid)
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

    def test_save_with_new_explicit_pk_should_insert(self):
        """
        When a model with a primary key that has a default is saved with an
        explicit pk value that doesn't exist in the database, it should INSERT
        a new record.
        """
        from uuid import uuid4

        # Create a new UUID that doesn't exist in the database
        new_uuid = uuid4()

        # Create an object with an explicit pk that doesn't exist
        obj = PrimaryKeyWithDefault(uuid=new_uuid)

        # This should perform an INSERT
        obj.save()

        # Verify the object was created with the specified UUID
        self.assertEqual(obj.uuid, new_uuid)
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
