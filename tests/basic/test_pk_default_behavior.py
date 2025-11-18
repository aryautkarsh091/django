"""
Test for the bug fix regarding saving model instances with explicit pk value
when the pk field has a default.

Related to ticket #30636 - Change in behaviour when saving a model instance
with an explicit pk value if the pk field has a default.
"""
from datetime import datetime
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import PrimaryKeyWithDefault


class PrimaryKeyWithDefaultTests(TestCase):

    def test_save_with_explicit_pk_does_update_then_insert(self):
        """
        When saving a model instance with an explicit pk value (pk field has
        a default), Django should try UPDATE first, then INSERT if the object
        doesn't exist - not just INSERT directly.

        This is the backwards-compatible behavior from Django 2.2 and earlier.
        """
        # Create an initial object
        obj1 = PrimaryKeyWithDefault.objects.create()
        pk_value = obj1.uuid

        # Create a new instance with the same pk - should UPDATE
        obj2 = PrimaryKeyWithDefault(uuid=pk_value)
        # This should do an UPDATE (no IntegrityError should occur)
        obj2.save()

        # Verify only one object exists in database
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        self.assertEqual(PrimaryKeyWithDefault.objects.get().uuid, pk_value)

    def test_save_without_explicit_pk_does_insert_only(self):
        """
        When saving a model instance WITHOUT an explicit pk value (pk field has
        a default), Django should do INSERT only (skip UPDATE attempt).

        This is the optimized behavior from the fix for ticket #29260.
        """
        # This should only do 1 query (INSERT) since pk is not set
        with self.assertNumQueries(1):
            obj = PrimaryKeyWithDefault()
            obj.save()

        self.assertIsNotNone(obj.uuid)
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

    def test_save_with_explicit_pk_inserts_if_not_exists(self):
        """
        When saving a model instance with an explicit pk value (pk field has
        a default) that doesn't exist in the database, Django should INSERT
        after attempting UPDATE.
        """
        import uuid
        new_uuid = uuid.uuid4()

        # Create instance with explicit pk that doesn't exist
        obj = PrimaryKeyWithDefault(uuid=new_uuid)
        obj.save()

        # Should successfully insert
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        self.assertEqual(PrimaryKeyWithDefault.objects.get().uuid, new_uuid)

    def test_loaddata_scenario(self):
        """
        Test the loaddata management command scenario where fixtures contain
        explicit pk values and objects already exist.

        This should UPDATE existing objects, not fail with IntegrityError.
        """
        # Simulate loaddata: create object with explicit pk
        import uuid
        fixture_uuid = uuid.uuid4()
        obj1 = PrimaryKeyWithDefault(uuid=fixture_uuid)
        obj1.save()

        # Load the same fixture again (same pk)
        obj2 = PrimaryKeyWithDefault(uuid=fixture_uuid)
        obj2.save()  # Should UPDATE, not raise IntegrityError

        # Should still have only one object
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
