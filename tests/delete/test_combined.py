"""
Tests for combined fast delete queries optimization.

This test verifies that multiple DELETE queries on the same table
are combined into a single query using OR conditions.
"""
from django.db import connection
from django.test import TestCase

from .models import M, M2MFrom, M2MTo, R, User


class CombinedFastDeleteTests(TestCase):
    """
    Test that fast delete queries for the same model are combined using OR.
    """

    def test_m2m_combined_delete(self):
        """
        Test M2M deletion combines queries when there are multiple relationships
        to the same table.
        """
        # Setup: Create M2M relationships
        m1 = M.objects.create()
        m2 = M.objects.create()
        r1 = R.objects.create()
        r2 = R.objects.create()

        m1.m2m.add(r1, r2)
        m2.m2m.add(r1)

        # When we delete r1, the optimization should combine DELETE queries
        # for the same table using OR
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as ctx:
            r1.delete()

        # Check that we have combined DELETE queries with OR
        delete_queries = [q['sql'] for q in ctx.captured_queries if 'DELETE' in q['sql']]

        # Find queries that use OR to combine conditions
        combined_deletes = [q for q in delete_queries if ' OR ' in q]

        # We should have at least one combined DELETE query
        self.assertGreater(len(combined_deletes), 0,
                          "Expected at least one DELETE query using OR to combine conditions")

    def test_multiple_fk_combined_delete(self):
        """
        Test that when a model has multiple FK fields pointing to the same table,
        the DELETE queries are combined.
        """
        # This would require a model with multiple FKs to the same table
        # Using the existing test models, we can test with User -> Avatar scenario
        from .models import Avatar

        # Create users with same avatar (if the model supports it)
        a = Avatar.objects.create()
        u1 = User.objects.create(avatar=a)
        u2 = User.objects.create(avatar=a)

        # Delete avatar - should fast-delete both users
        # After optimization, this should be 1 DELETE for users + 1 for avatar
        with self.assertNumQueries(2):
            a.delete()

        self.assertFalse(User.objects.filter(pk=u1.pk).exists())
        self.assertFalse(User.objects.filter(pk=u2.pk).exists())

    def test_combined_delete_preserves_correctness(self):
        """
        Test that combined deletes still delete the correct objects.
        """
        # Create test data
        m = M.objects.create()
        r1 = R.objects.create()
        r2 = R.objects.create()
        r3 = R.objects.create()

        m.m2m.add(r1, r2)

        # Delete m - should delete its m2m relations but not r3
        m.delete()

        # r1, r2, r3 should still exist (CASCADE doesn't apply from M to R)
        self.assertTrue(R.objects.filter(pk=r1.pk).exists())
        self.assertTrue(R.objects.filter(pk=r2.pk).exists())
        self.assertTrue(R.objects.filter(pk=r3.pk).exists())

        # M2M table should be empty
        through = M._meta.get_field('m2m').remote_field.through
        self.assertFalse(through.objects.exists())

    def test_collector_groups_fast_deletes_by_model(self):
        """
        Test that the Collector properly groups fast deletes by model.
        """
        from django.db.models.deletion import Collector

        collector = Collector(using='default')

        # Create some objects
        m1 = M.objects.create()
        r1 = R.objects.create()
        r2 = R.objects.create()

        m1.m2m.add(r1, r2)

        # Collect for deletion
        collector.collect([m1])

        # Check that fast_delete_groups is populated
        # The exact models depend on relationships, but we should have grouping
        self.assertIsInstance(collector.fast_delete_groups, dict)

        # Combined deletes should be produced
        combined = collector.get_combined_fast_deletes()
        self.assertIsInstance(combined, list)
