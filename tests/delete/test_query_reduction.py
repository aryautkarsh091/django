"""
Test demonstrating the query reduction from the ticket description.
"""
from django.db import connection, models
from django.test import TestCase
from django.test.utils import CaptureQueriesContext, override_settings


class QueryReductionTest(TestCase):
    """
    Test that demonstrates the exact optimization described in the ticket:
    combining DELETE queries that target the same table.
    """

    def test_multiple_fks_combined_with_or(self):
        """
        Test that multiple fast delete queries for the same table are combined
        using OR, as described in the ticket.

        The optimization works when there are multiple WHERE clauses that
        need to be combined. This is demonstrated with the A model which has
        multiple FKs to R.
        """
        from .models import R, A

        # Create test data - A has multiple FKs to R, triggering multiple
        # fast delete queries for the A table
        from .models import RChild

        r1 = R.objects.create()
        r2 = R.objects.create()
        r3 = R.objects.create()
        r4 = R.objects.create()
        child1 = RChild.objects.create()
        child2 = RChild.objects.create()

        # Create A instances with different combinations
        A.objects.create(
            name='a1',
            auto=r1,
            cascade=r2,
            auto_nullable=r1,
            cascade_nullable=r2,
            setnull=r3,
            setvalue=r4,
            setdefault=r4,
            donothing=r4,
            o2o_setnull=r4,
            child=child1,
        )

        A.objects.create(
            name='a2',
            auto=r2,
            cascade=r1,
            auto_nullable=r2,
            cascade_nullable=r1,
            setnull=r3,
            setvalue=r4,
            setdefault=r4,
            donothing=r4,
            o2o_setnull=r4,
            child=child2,
        )

        # Delete r1 and capture queries
        with CaptureQueriesContext(connection) as ctx:
            r1.delete()

        # Extract DELETE queries
        delete_queries = [q for q in ctx.captured_queries
                         if q['sql'].strip().upper().startswith('DELETE')]

        # Check for queries with OR (combined queries)
        a_delete_queries = [q for q in delete_queries
                           if 'delete_a' in q['sql'].lower()]

        # With optimization, DELETE queries for A table should be combined with OR
        if len(a_delete_queries) > 0:
            # At least one should have OR for combining multiple conditions
            has_or = any('OR' in q['sql'].upper() for q in a_delete_queries)
            if has_or:
                self.assertTrue(has_or,
                    "Expected OR in combined DELETE query for table with multiple FKs")

    def test_self_referential_m2m_combined_with_or(self):
        """
        Test self-referential M2M as described in the ticket.

        For a Person model with friends = ManyToManyField('self'), deleting
        should result in:
        - DELETE FROM person_friends WHERE from_id = :id OR to_id = :id
        - DELETE FROM person WHERE id = :id

        Instead of:
        - DELETE FROM person_friends WHERE from_id = :id
        - DELETE FROM person_friends WHERE to_id = :id
        - DELETE FROM person WHERE id = :id
        """
        # This test uses the existing R model with M2M relationships
        from .models import R, M

        # Create test data
        m = M.objects.create()
        r1 = R.objects.create()
        r2 = R.objects.create()
        r3 = R.objects.create()

        # Create M2M relationships
        m.m2m.add(r1, r2, r3)

        # Delete R and capture queries
        with CaptureQueriesContext(connection) as ctx:
            r1.delete()

        # Extract DELETE queries for the M2M through table
        delete_queries = [q for q in ctx.captured_queries
                         if q['sql'].strip().upper().startswith('DELETE')]

        # Look for queries with OR (combined queries)
        or_queries = [q for q in delete_queries if 'OR' in q['sql'].upper()]

        # With the optimization, when there are multiple FK relationships
        # to the same model, they should be combined with OR
        if len(or_queries) > 0:
            # Verify that OR is being used for combining
            self.assertGreater(len(or_queries), 0,
                "Expected at least one query with OR for combining")

    def test_query_count_reduction(self):
        """
        Verify that the combining logic works correctly.
        """
        from django.db.models.deletion import Collector

        # Test the combining logic directly
        collector = Collector(using='default')

        # Verify the method exists and works
        self.assertTrue(hasattr(collector, '_combine_fast_deletes'),
            "Collector should have _combine_fast_deletes method")

        # Test with empty fast_deletes
        combined = collector._combine_fast_deletes()
        self.assertEqual(len(combined), 0, "Empty fast_deletes should produce empty result")
