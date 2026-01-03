"""
Test for the exact scenario described in the bug report.
"""
from datetime import datetime
from uuid import uuid4

from django.db import models
from django.test import TestCase

from .models import PrimaryKeyWithDefault


class BugScenarioTest(TestCase):
    """
    Test the exact scenario from the bug report:

    In Django 2.2 and earlier, the following commands would result in an
    INSERT followed by an UPDATE:

    s0 = Sample.objects.create()
    s1 = Sample(pk=s0.pk, name='Test 1')
    s1.save()

    However, in Django 3.0, this results in two INSERTs (the second fails).

    This test verifies the fix restores the correct behavior.
    """

    def test_explicit_pk_with_default_updates_existing(self):
        """
        When creating an instance with an explicit pk that matches an existing
        record, save() should perform an UPDATE, not an INSERT.
        """
        # Create the first instance
        s0 = PrimaryKeyWithDefault.objects.create()
        pk_value = s0.pk

        # Create a second instance with the SAME pk (explicitly set)
        s1 = PrimaryKeyWithDefault(uuid=pk_value)

        # This should perform an UPDATE, not an INSERT
        # In Django 3.0 with the bug, this would fail with IntegrityError
        s1.save()

        # Verify there's still only one record
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

        # Verify the record exists with the same pk
        obj = PrimaryKeyWithDefault.objects.get(pk=pk_value)
        self.assertEqual(obj.pk, pk_value)

    def test_explicit_pk_with_default_multiple_saves(self):
        """
        Test multiple saves with explicit pk.
        """
        # Create initial instance
        s0 = PrimaryKeyWithDefault.objects.create()
        pk_value = s0.pk

        # Create new instance with same pk
        s1 = PrimaryKeyWithDefault(uuid=pk_value)
        s1.save()

        # Save again - should still UPDATE
        s1.save()

        # Verify still only one record
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

    def test_without_explicit_pk_still_optimized(self):
        """
        Verify that when pk is NOT explicitly set, we still get the
        optimization (1 query instead of SELECT + INSERT).
        """
        # Create instance without explicit pk
        obj = PrimaryKeyWithDefault()

        # Should be 1 query (INSERT only, no SELECT)
        with self.assertNumQueries(1):
            obj.save()

        self.assertIsNotNone(obj.pk)
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

    def test_loaddata_scenario(self):
        """
        Test the loaddata scenario: loading fixtures with explicit pk values
        multiple times should work (UPDATE on subsequent loads).
        """
        # First load - INSERT
        pk1 = uuid4()
        obj1 = PrimaryKeyWithDefault(uuid=pk1)
        obj1.save()

        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

        # Second "load" of same fixture - should UPDATE, not INSERT
        obj2 = PrimaryKeyWithDefault(uuid=pk1)
        obj2.save()

        # Should still be 1 record
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

        # Third "load" - still should UPDATE
        obj3 = PrimaryKeyWithDefault(uuid=pk1)
        obj3.save()

        # Should still be 1 record
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
