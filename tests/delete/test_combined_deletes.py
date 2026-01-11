"""
Tests for combined fast delete queries optimization.
"""
from django.db import connection
from django.db.models.deletion import Collector
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import M, R


class CombinedFastDeleteTests(TestCase):
    """
    Tests to ensure that fast delete queries targeting the same table
    are combined using OR to reduce the number of database roundtrips.
    """

    def test_m2m_combined_delete(self):
        """
        Test that deleting an object with M2M relationships results in a
        single DELETE query for the through table instead of multiple queries
        when fast delete conditions for the same table are combined.
        """
        # Create a model with M2M relationship
        m1 = M.objects.create()
        m2 = M.objects.create()
        r1 = R.objects.create()
        r2 = R.objects.create()

        # Add relationships
        m1.m2m.add(r1, r2)
        m2.m2m.add(r1)

        # Delete r1 and count queries
        # Expected: 1 query to delete from through table, 1 query to delete r1
        with CaptureQueriesContext(connection) as ctx:
            r1.delete()

        # Find DELETE queries for the through table
        through_table = M._meta.get_field('m2m').remote_field.through._meta.db_table
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'] and through_table in q['sql']]

        # Should be only 1 DELETE query for the through table
        # (combining what would have been multiple batched queries)
        self.assertEqual(len(delete_queries), 1,
                         f"Expected 1 DELETE query for {through_table}, got {len(delete_queries)}")

    def test_multiple_fk_combined_delete(self):
        """
        Test that deleting an object referenced by multiple foreign keys
        from the same table results in combined DELETE queries.
        
        This simulates a scenario like:
        class Entry(models.Model):
            created_by = models.ForeignKey(User)
            updated_by = models.ForeignKey(User)
        
        Where deleting a User should result in a single DELETE query
        for Entry table with OR conditions.
        """
        # Note: The actual test would need models with multiple FKs
        # For now, we test the collector behavior directly
        r = R.objects.create()
        collector = Collector(using='default')
        
        # Simulate multiple querysets for the same table
        qs1 = M.objects.filter(id=1)
        qs2 = M.objects.filter(id=2)
        
        collector.fast_deletes = [qs1, qs2]
        
        # Get combined deletes
        combined = collector._combine_fast_deletes()
        
        # Should result in a single combined queryset
        self.assertEqual(len(combined), 1, 
                         "Multiple fast deletes for the same table should be combined")

    def test_different_tables_not_combined(self):
        """
        Test that fast deletes for different tables are not combined.
        """
        collector = Collector(using='default')
        
        # Querysets for different models
        qs1 = M.objects.filter(id=1)
        qs2 = R.objects.filter(id=1)
        
        collector.fast_deletes = [qs1, qs2]
        
        # Get combined deletes
        combined = collector._combine_fast_deletes()
        
        # Should result in two separate querysets
        self.assertEqual(len(combined), 2, 
                         "Fast deletes for different tables should not be combined")

    def test_single_fast_delete_unchanged(self):
        """
        Test that a single fast delete is not modified.
        """
        collector = Collector(using='default')
        
        qs = M.objects.filter(id=1)
        collector.fast_deletes = [qs]
        
        # Get combined deletes
        combined = collector._combine_fast_deletes()
        
        # Should result in the same single queryset
        self.assertEqual(len(combined), 1)
        self.assertEqual(combined[0], qs)
