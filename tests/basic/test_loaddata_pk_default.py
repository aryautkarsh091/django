"""
Test for loaddata behavior with models that have PK defaults.
This is a regression test for the issue where Django 3.0+ would fail when
loading fixtures with explicit PK values on models with PK defaults.
"""
import io
import uuid

from django.core import serializers
from django.core.management import call_command
from django.test import TestCase

from .models import PrimaryKeyWithDefault


class LoadDataWithPKDefaultTests(TestCase):
    """
    Tests for loading fixtures with explicit PK values on models with PK defaults.
    """

    def test_loaddata_with_explicit_pk_updates_existing_record(self):
        """
        When loading a fixture with an explicit PK value that already exists in the
        database, Django should update the existing record rather than attempting
        an INSERT.

        This is important for the loaddata management command to work correctly
        when loading the same fixture multiple times.
        """
        # Create an initial object
        pk_value = uuid.UUID('12345678-1234-5678-1234-567812345678')
        obj1 = PrimaryKeyWithDefault(uuid=pk_value)
        obj1.save()

        # Verify it was saved
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

        # Serialize it to JSON
        fixture_data = serializers.serialize('json', [obj1])

        # Clear the database
        PrimaryKeyWithDefault.objects.all().delete()
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 0)

        # Load the fixture (this should INSERT)
        for obj in serializers.deserialize('json', fixture_data):
            obj.save()

        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        obj_from_db = PrimaryKeyWithDefault.objects.get()
        self.assertEqual(obj_from_db.uuid, pk_value)

        # Load the fixture again (this should UPDATE, not INSERT)
        # In Django 3.0+ before this fix, this would raise an IntegrityError
        for obj in serializers.deserialize('json', fixture_data):
            obj.save()

        # Should still have only one record
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        obj_from_db = PrimaryKeyWithDefault.objects.get()
        self.assertEqual(obj_from_db.uuid, pk_value)

    def test_deserialized_object_has_pk_explicitly_set(self):
        """
        Verify that deserialized objects have pk_explicitly_set=True
        so they attempt an UPDATE instead of forcing an INSERT.
        """
        pk_value = uuid.UUID('12345678-1234-5678-1234-567812345678')
        obj = PrimaryKeyWithDefault(uuid=pk_value)
        obj.save()

        # Serialize and deserialize
        fixture_data = serializers.serialize('json', [obj])
        deserialized_obj = list(serializers.deserialize('json', fixture_data))[0].object

        # The deserialized object should have pk_explicitly_set=True
        self.assertTrue(deserialized_obj._state.pk_explicitly_set)

        # The object should be marked as adding (not loaded from DB)
        self.assertTrue(deserialized_obj._state.adding)
