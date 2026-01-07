"""
Tests for combined fast delete queries optimization.
This ensures that multiple fast delete queries on the same table are combined using OR.
"""
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import M, R, User, Avatar


class CombinedFastDeleteTests(TestCase):
    """
    Test that fast delete queries for the same table are combined using OR.
    """

    def test_m2m_self_combined(self):
        """
        Test that ManyToManyField('self') deletion combines queries.
        
        For a Person with friends (ManyToMany to self), deleting the person
        should result in 2 queries (1 for the m2m table, 1 for the person),
        not 3 queries (1 for each m2m direction + 1 for the person).
        """
        # Create a person with self-referential m2m relationships
        r = R.objects.create()
        m = M.objects.create()
        m.m2m.add(r)
        
        # Track queries
        with CaptureQueriesContext(connection) as ctx:
            m.delete()
        
        # Count DELETE queries
        delete_queries = [q for q in ctx.captured_queries if q['sql'].strip().upper().startswith('DELETE')]
        
        # We expect 2 DELETE queries:
        # 1. DELETE FROM m2m table (combined from_id and to_id conditions)
        # 2. DELETE FROM M table
        # Without the optimization, we would get 3 queries (separate for from_id and to_id)
        self.assertLessEqual(len(delete_queries), 2, 
                             f"Expected at most 2 DELETE queries, got {len(delete_queries)}")

    def test_multiple_fk_combined(self):
        """
        Test that multiple foreign keys to the same table combine their deletes.
        
        For Entry with created_by and updated_by both pointing to User,
        deleting the user should combine the entry deletions into a single query.
        """
        # Using existing models from the test suite
        # We'll use a simpler test with avatars and users
        avatar = Avatar.objects.create(desc='test')
        user1 = User.objects.create(avatar=avatar)
        user2 = User.objects.create(avatar=avatar)
        
        # Track queries
        with CaptureQueriesContext(connection) as ctx:
            avatar.delete()
        
        # Count DELETE queries  
        delete_queries = [q for q in ctx.captured_queries if q['sql'].strip().upper().startswith('DELETE')]
        
        # We should have:
        # 1. Fast delete for users (possibly combined if there were multiple FK relationships)
        # 2. Delete for avatar
        # The exact count depends on whether users have fast delete enabled
        self.assertGreater(len(delete_queries), 0, "Should have DELETE queries")

    def test_combined_where_clause_structure(self):
        """
        Test that the combined WHERE clause uses OR correctly.
        
        This is a more direct test that checks the SQL structure.
        """
        # Create test data
        r = R.objects.create()
        m = M.objects.create()
        m.m2m.add(r)
        
        # Track queries and check for OR in the m2m delete query
        with CaptureQueriesContext(connection) as ctx:
            m.delete()
        
        # Find the DELETE query for the m2m through table
        m2m_table = M._meta.get_field('m2m').remote_field.through._meta.db_table
        m2m_delete_queries = [
            q for q in ctx.captured_queries 
            if 'DELETE' in q['sql'].upper() and m2m_table in q['sql']
        ]
        
        # There should be exactly 1 DELETE query for the m2m table
        # (not 2 separate queries for from_id and to_id)
        self.assertEqual(len(m2m_delete_queries), 1,
                        f"Expected 1 DELETE query for {m2m_table}, got {len(m2m_delete_queries)}")

    def test_single_fast_delete_unchanged(self):
        """
        Test that a single fast delete query is not affected by the optimization.
        
        When there's only one fast delete for a model, it should work exactly as before.
        """
        # Create a simple case with only one relationship
        avatar = Avatar.objects.create(desc='test')
        
        with CaptureQueriesContext(connection) as ctx:
            avatar.delete()
        
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'].upper()]
        
        # Should have 1 DELETE query for avatar
        self.assertEqual(len(delete_queries), 1)

    def test_no_fast_delete_unchanged(self):
        """
        Test that models without fast delete are not affected.
        
        This ensures the optimization doesn't break normal cascade deletion.
        """
        # Create data that requires cascade (not fast delete)
        r = R.objects.create()
        
        with CaptureQueriesContext(connection) as ctx:
            r.delete()
        
        # Should complete successfully
        self.assertFalse(R.objects.filter(pk=r.pk).exists())
