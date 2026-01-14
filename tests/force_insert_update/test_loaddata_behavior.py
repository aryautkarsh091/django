"""
Tests for loaddata command behavior with models that have pk defaults.
This ensures that fixtures can be loaded multiple times without errors.
"""
import os
import tempfile
from uuid import UUID

from django.core.management import call_command
from django.db import models
from django.test import TestCase


class LoadDataModel(models.Model):
    """Model with UUIDField as primary key with a default."""
    id = models.UUIDField(primary_key=True, default=lambda: UUID('12345678-1234-5678-1234-567812345678'))
    name = models.CharField(max_length=100)


class LoadDataBehaviorTests(TestCase):
    def test_loaddata_with_explicit_pk_multiple_times(self):
        """
        Test that a fixture with explicit pk values can be loaded multiple times
        when the pk field has a default value. This should update existing records
        rather than trying to insert duplicates.
        """
        # Create a fixture file
        fixture_data = '''[
            {
                "model": "force_insert_update.loaddatamodel",
                "pk": "12345678-1234-5678-1234-567812345678",
                "fields": {
                    "name": "Test Object"
                }
            }
        ]'''

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(fixture_data)
            fixture_file = f.name

        try:
            # Load the fixture for the first time
            call_command('loaddata', fixture_file, verbosity=0)
            self.assertEqual(LoadDataModel.objects.count(), 1)
            obj = LoadDataModel.objects.get()
            self.assertEqual(obj.name, 'Test Object')

            # Modify the object
            obj.name = 'Modified'
            obj.save()
            self.assertEqual(LoadDataModel.objects.get().name, 'Modified')

            # Load the fixture again - this should update the existing record
            # rather than trying to insert a duplicate
            call_command('loaddata', fixture_file, verbosity=0)
            self.assertEqual(LoadDataModel.objects.count(), 1)
            # The fixture should have restored the original value
            self.assertEqual(LoadDataModel.objects.get().name, 'Test Object')
        finally:
            os.unlink(fixture_file)
