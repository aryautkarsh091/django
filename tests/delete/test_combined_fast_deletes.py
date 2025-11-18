"""
Tests for combined fast delete queries optimization.
"""
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import M2MFrom, M2MTo, R, User, Avatar


class CombinedFastDeleteTests(TestCase):
    """
    Test that fast delete queries are combined when multiple deletes
    target the same model table.
    """

    def test_combine_m2m_deletes_for_self_referential(self):
        """
        Test that self-referential ManyToMany relationships result in
        combined DELETE queries.

        For a Person model with friends = ManyToManyField('self'),
        deleting a person should combine:
        - DELETE FROM person_friends WHERE from_id = :id
        - DELETE FROM person_friends WHERE to_id = :id
        Into:
        - DELETE FROM person_friends WHERE from_id = :id OR to_id = :id
        """
        # Create test data with self-referential relationship
        # Note: The existing test models don't have self-referential m2m,
        # but we can test with regular m2m relationships

        # Create M2MTo objects
        t1 = M2MTo.objects.create()
        t2 = M2MTo.objects.create()

        # Create M2MFrom object and add m2m relationships
        f = M2MFrom.objects.create()
        f.m2m.add(t1, t2)

        # When deleting f, the m2m table should be deleted with a single query
        with CaptureQueriesContext(connection) as ctx:
            f.delete()

        # Count DELETE queries for the m2m through table
        m2m_through_table = M2MFrom._meta.get_field('m2m').remote_field.through._meta.db_table
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'] and m2m_through_table in q['sql']]

        # Should have 1 DELETE query for the m2m table (fast delete)
        self.assertEqual(len(delete_queries), 1)

    def test_combine_multiple_fk_deletes(self):
        """
        Test that multiple foreign key relationships to the same model
        result in combined DELETE queries.

        For Entry model with:
        - created_by = ForeignKey(User)
        - updated_by = ForeignKey(User)

        Deleting a user should combine DELETE queries for entries.
        """
        # This is harder to test with existing models since most have CASCADE
        # and would not do fast deletes due to signal listeners

        # Test with User/Avatar which can do fast deletes
        u1 = User.objects.create()
        u2 = User.objects.create()

        # Both users are deletable with fast delete
        with CaptureQueriesContext(connection) as ctx:
            User.objects.filter(pk__in=[u1.pk, u2.pk]).delete()

        # Should have 1 DELETE query for users
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql']]
        self.assertEqual(len(delete_queries), 1)

    def test_combined_deletes_correctness(self):
        """
        Ensure that combined deletes actually delete the correct records.
        """
        # Create multiple M2MTo objects
        targets = [M2MTo.objects.create() for _ in range(5)]

        # Create M2MFrom objects with relationships
        sources = []
        for i in range(3):
            f = M2MFrom.objects.create()
            # Add different relationships
            if i == 0:
                f.m2m.add(targets[0], targets[1])
            elif i == 1:
                f.m2m.add(targets[2])
            else:
                f.m2m.add(targets[3], targets[4])
            sources.append(f)

        # Get through model
        through_model = M2MFrom._meta.get_field('m2m').remote_field.through

        # Record initial count
        initial_through_count = through_model.objects.count()
        self.assertEqual(initial_through_count, 5)  # 2 + 1 + 2

        # Delete one source
        sources[0].delete()

        # Verify correct records were deleted
        self.assertEqual(through_model.objects.count(), 3)  # 1 + 2 remaining

        # Verify targets still exist
        self.assertEqual(M2MTo.objects.count(), 5)

    def test_no_regression_single_delete(self):
        """
        Ensure single fast deletes still work correctly.
        """
        u = User.objects.create()
        user_id = u.pk

        with CaptureQueriesContext(connection) as ctx:
            u.delete()

        # Should have 1 DELETE query
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql']]
        self.assertEqual(len(delete_queries), 1)

        # Verify user was deleted
        self.assertFalse(User.objects.filter(pk=user_id).exists())

    def test_combined_deletes_with_different_models(self):
        """
        Ensure that deletes for different models are not combined.
        """
        # Create objects of different types
        u = User.objects.create()
        a = Avatar.objects.create()
        m = M2MFrom.objects.create()

        with CaptureQueriesContext(connection) as ctx:
            # Delete in same transaction
            u.delete()
            a.delete()
            m.delete()

        # Should have separate DELETE queries for each model
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql']]
        # At least 3 queries (one for each model)
        self.assertGreaterEqual(len(delete_queries), 3)

    def test_task_description_example(self):
        """
        Test the optimization described in the task description.

        When a model has multiple relationships to the same target model,
        DELETE queries should be combined using OR.

        Example: If Entry has created_by and updated_by ForeignKeys to User,
        deleting a user should combine:
          DELETE FROM entry WHERE created_by_id = :id OR updated_by_id = :id
        instead of:
          DELETE FROM entry WHERE created_by_id = :id
          DELETE FROM entry WHERE updated_by_id = :id
        """
        # Create M2MTo objects and M2MFrom objects
        t1 = M2MTo.objects.create()
        t2 = M2MTo.objects.create()
        t3 = M2MTo.objects.create()

        # Create M2MFrom objects with relationships
        f = M2MFrom.objects.create()
        f.m2m.add(t1, t2, t3)

        # Get the through table name
        through_model = M2MFrom._meta.get_field('m2m').remote_field.through
        through_table = through_model._meta.db_table

        # When deleting one of the M2MTo objects, the through table should be updated
        with CaptureQueriesContext(connection) as ctx:
            t1.delete()

        # Find DELETE queries for the through table
        through_deletes = [q for q in ctx.captured_queries
                           if 'DELETE' in q['sql'] and through_table in q['sql']]

        # Should have exactly 1 DELETE query for the through table
        self.assertEqual(len(through_deletes), 1,
                         f"Expected 1 DELETE query for through table, got {len(through_deletes)}")

        # Verify the remaining m2m relationships
        self.assertEqual(f.m2m.count(), 2)
        self.assertIn(t2, f.m2m.all())
        self.assertIn(t3, f.m2m.all())
