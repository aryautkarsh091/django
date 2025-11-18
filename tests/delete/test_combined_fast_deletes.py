"""
Tests for combined fast delete query optimization.

This optimization combines multiple DELETE queries for the same table
into a single query using OR conditions.
"""
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import M, MR, R


class CombinedFastDeleteTests(TestCase):
    """
    Tests for the optimization that combines fast delete queries.
    """

    def test_existing_m2m_delete_still_works(self):
        """
        Test that the optimization doesn't break existing M2M delete behavior.
        """
        m = M.objects.create()
        r = R.objects.create()
        MR.objects.create(m=m, r=r)

        # This should still work correctly
        r.delete()
        self.assertFalse(MR.objects.exists())

        # And the reverse
        m = M.objects.create()
        r = R.objects.create()
        MR.objects.create(m=m, r=r)
        m.delete()
        self.assertFalse(MR.objects.exists())

    def test_single_fast_delete_unchanged(self):
        """
        Test that single fast deletes still work as before.
        """
        r1 = R.objects.create()
        r2 = R.objects.create()

        # Delete r1 and verify it works correctly
        r1.delete()

        # Verify r1 is deleted but r2 remains
        self.assertFalse(R.objects.filter(pk=r1.pk).exists())
        self.assertTrue(R.objects.filter(pk=r2.pk).exists())

    def test_combined_deletes_return_correct_counts(self):
        """
        Test that combined deletes return accurate deletion counts.
        """
        m1 = M.objects.create()
        m2 = M.objects.create()

        r = R.objects.create()

        # Create multiple MR entries
        MR.objects.create(m=m1, r=r)
        MR.objects.create(m=m2, r=r)

        # Delete R and check counts
        deleted, counts = r.delete()

        # Should have deleted 1 R and 2 MR entries
        self.assertEqual(counts[R._meta.label], 1)
        self.assertEqual(counts[MR._meta.label], 2)
        self.assertEqual(deleted, 3)
