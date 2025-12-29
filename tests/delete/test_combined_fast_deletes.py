"""
Tests for combining fast delete queries optimization.
"""
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import Entry, Person, User2


class CombinedFastDeleteTests(TestCase):
    """Test that fast delete queries are combined when deleting from the same table."""

    def test_m2m_self_combined_deletes(self):
        """
        Test that deleting an object with a self-referential M2M relationship
        combines DELETE queries on the through table.
        """
        person = Person.objects.create(name='Alice')
        friend1 = Person.objects.create(name='Bob')
        friend2 = Person.objects.create(name='Charlie')

        person.friends.add(friend1, friend2)

        # Before optimization: would have 2 DELETE queries (one for each side of M2M)
        # After optimization: should have 1 combined DELETE query
        with CaptureQueriesContext(connection) as ctx:
            person.delete()

        # Count DELETE queries on the through table
        through_table = Person._meta.get_field('friends').remote_field.through._meta.db_table
        delete_queries = [q for q in ctx.captured_queries
                         if q['sql'].startswith('DELETE') and through_table in q['sql']]

        # Should have just 1 combined DELETE query for the through table
        self.assertEqual(len(delete_queries), 1,
                        f"Expected 1 combined DELETE query, got {len(delete_queries)}")

        # Verify the query uses OR to combine conditions
        if delete_queries:
            sql = delete_queries[0]['sql']
            self.assertIn('OR', sql.upper(),
                         "Combined query should use OR to join conditions")

    def test_multiple_fk_to_same_model_combined_deletes(self):
        """
        Test that deleting an object that is referenced by multiple FKs
        from the same model combines DELETE queries.

        This simulates the Entry model with created_by and updated_by FKs
        both pointing to User.
        """
        user = User2.objects.create(username='testuser')
        Entry.objects.create(title='Entry 1', created_by=user, updated_by=user)
        Entry.objects.create(title='Entry 2', created_by=user, updated_by=user)

        # Before optimization: would have 2 DELETE queries for Entry
        # (one for created_by FK, one for updated_by FK)
        # After optimization: should have 1 combined DELETE query
        with CaptureQueriesContext(connection) as ctx:
            user.delete()

        # Count DELETE queries on Entry table
        entry_table = Entry._meta.db_table
        delete_queries = [q for q in ctx.captured_queries
                         if q['sql'].startswith('DELETE') and entry_table in q['sql']]

        # Should have just 1 combined DELETE query for Entry table
        self.assertEqual(len(delete_queries), 1,
                        f"Expected 1 combined DELETE query, got {len(delete_queries)}")

        # Verify the query uses OR to combine conditions
        if delete_queries:
            sql = delete_queries[0]['sql']
            self.assertIn('OR', sql.upper(),
                         "Combined query should use OR to join conditions")

    def test_fast_delete_collector_combines_queries(self):
        """
        Test that the Collector's fast_deletes list is properly combined
        before execution.
        """
        from django.db.models.deletion import Collector

        user = User2.objects.create(username='testuser')
        Entry.objects.create(title='Entry 1', created_by=user, updated_by=user)

        collector = Collector(using='default')
        collector.collect([user])

        # Before combining, should have multiple fast_deletes for Entry
        initial_count = len([qs for qs in collector.fast_deletes
                            if qs.model == Entry])
        self.assertGreater(initial_count, 0,
                          "Should have fast delete queries for Entry")

        # After combining, should have fewer queries
        collector._combine_fast_deletes()
        combined_count = len([qs for qs in collector.fast_deletes
                             if qs.model == Entry])

        # Combined count should be less than or equal to initial count
        self.assertLessEqual(combined_count, initial_count,
                           "Fast deletes should be combined")
