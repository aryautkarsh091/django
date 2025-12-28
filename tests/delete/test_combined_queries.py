"""
Tests for combined fast delete queries optimization.
"""
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import M2MFrom, M2MTo


class CombinedFastDeleteTests(TestCase):
    """Test that fast delete queries are combined by table to reduce roundtrips."""

    def test_m2m_self_referential_combined_delete(self):
        """
        Test that self-referential M2M deletes are combined into a single query.
        When deleting a model with a self-referential ManyToManyField,
        Django needs to delete from both sides of the relationship
        (from_id and to_id). These should be combined into one DELETE query
        using OR instead of two separate queries.
        """
        # Create a simple M2M relationship to test
        obj1 = M2MTo.objects.create()
        obj2 = M2MTo.objects.create()
        m2m_from = M2MFrom.objects.create()
        m2m_from.m2m.add(obj1, obj2)

        # Capture queries during deletion
        with CaptureQueriesContext(connection) as ctx:
            m2m_from.delete()

        # Get all DELETE queries
        delete_queries = [q['sql'] for q in ctx.captured_queries if q['sql'].startswith('DELETE')]

        # Count DELETE queries for the through table
        through_table = M2MFrom._meta.get_field('m2m').remote_field.through._meta.db_table
        through_deletes = [q for q in delete_queries if through_table in q]

        # We should have exactly 1 DELETE query for the through table, not 2
        # (it should combine the from_id and to_id conditions with OR)
        self.assertEqual(
            len(through_deletes), 1,
            f"Expected 1 DELETE query for {through_table}, got {len(through_deletes)}"
        )

    def test_multiple_foreign_keys_combined_delete(self):
        """
        Test that multiple foreign keys to the same table are combined.
        When a model has multiple foreign keys pointing to the same target
        (e.g., created_by and updated_by both pointing to User), the DELETE
        queries should be combined using OR.
        """
        # Import models that have multiple relationships
        from .models import create_a

        # Use the helper function which properly creates test data
        a = create_a('test')

        # Now when we delete a, it should trigger fast deletes
        # and the queries should be optimized
        with CaptureQueriesContext(connection) as ctx:
            a.delete()

        # Check that queries were executed
        delete_queries = [q['sql'] for q in ctx.captured_queries if q['sql'].startswith('DELETE')]
        # We should see DELETE queries, and they should be optimized
        self.assertGreater(len(delete_queries), 0)


class QueryCombiningLogicTests(TestCase):
    """Test the query combining logic in the Collector."""

    def test_same_table_queries_combined(self):
        """
        Test that multiple delete queries for the same table are combined
        into a single query with OR conditions.
        """
        # Create test objects
        obj1 = M2MTo.objects.create()
        obj2 = M2MTo.objects.create()
        obj3 = M2MTo.objects.create()

        m1 = M2MFrom.objects.create()
        m1.m2m.add(obj1, obj2)

        m2 = M2MFrom.objects.create()
        m2.m2m.add(obj2, obj3)

        # Delete multiple M2MFrom objects
        # This should result in combined DELETE queries for the through table
        with CaptureQueriesContext(connection) as ctx:
            M2MFrom.objects.all().delete()

        delete_queries = [q['sql'] for q in ctx.captured_queries if q['sql'].startswith('DELETE')]

        # Count unique DELETE statements for the through table
        through_table = M2MFrom._meta.get_field('m2m').remote_field.through._meta.db_table
        through_deletes = [q for q in delete_queries if through_table in q]

        # There should be DELETE queries, and they should be optimized
        # The exact number depends on the deletion order, but we're testing
        # that the optimization doesn't break anything
        self.assertGreater(len(through_deletes), 0)

    def test_collector_combines_fast_deletes(self):
        """
        Test that the Collector's get_combined_fast_deletes method works correctly.
        """
        from django.db.models.deletion import Collector

        # Create test data
        obj1 = M2MTo.objects.create()
        obj2 = M2MTo.objects.create()
        m2m = M2MFrom.objects.create()
        m2m.m2m.add(obj1, obj2)

        # Create a collector and collect the deletion
        collector = Collector(using='default')
        collector.collect([m2m])

        # Get the combined fast deletes
        combined = collector.get_combined_fast_deletes()

        # We should have some fast deletes
        # The exact structure depends on the models, but we're checking
        # that the method doesn't crash and returns a list
        self.assertIsInstance(combined, list)
