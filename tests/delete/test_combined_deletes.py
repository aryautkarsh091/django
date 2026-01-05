"""
Tests for combining fast delete queries optimization.
"""
from django.db import connection, models
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import BlogEntry, M2MFrom, M2MTo, Person, R, UserProfile


class CombinedFastDeleteTests(TestCase):
    """
    Test that fast delete queries for the same model are combined
    into a single DELETE query using OR conditions.
    """

    def test_m2m_self_referential_combines_deletes(self):
        """
        Test that deleting an object with self-referential M2M combines
        multiple DELETE queries for the same through table into one.

        This tests the scenario from the issue description:
        DELETE FROM person_friends WHERE from_id = :id OR to_id = :id
        Instead of two separate DELETE queries.
        """
        # Create persons with friendships
        p1 = Person.objects.create(name='Alice')
        p2 = Person.objects.create(name='Bob')
        p3 = Person.objects.create(name='Charlie')

        # p1 is friends with p2 and p3
        p1.friends.add(p2, p3)

        # Get the through model
        through_model = Person._meta.get_field('friends').remote_field.through

        # Verify initial state - 4 relationships because M2M('self') creates both directions
        initial_count = through_model.objects.filter(
            models.Q(from_person_id=p1.pk) | models.Q(to_person_id=p1.pk)
        ).count()
        self.assertEqual(initial_count, 4)  # p1->p2, p2->p1, p1->p3, p3->p1

        # Delete p1 and count queries
        with CaptureQueriesContext(connection) as ctx:
            p1.delete()

        # Count DELETE queries
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'].upper()]

        # There should be:
        # 1. One DELETE from person_friends (combined with OR)
        # 2. One DELETE from person table
        # Total: 2 DELETE queries instead of 3 (without optimization it would be 3:
        # one for from_person_id, one for to_person_id, one for person)
        self.assertEqual(len(delete_queries), 2,
                        f"Expected 2 DELETE queries but got {len(delete_queries)}. "
                        f"Queries: {[q['sql'] for q in delete_queries]}")

        # Verify correctness - all relationships involving p1 should be gone
        self.assertEqual(
            through_model.objects.filter(
                models.Q(from_person_id=p1.pk) | models.Q(to_person_id=p1.pk)
            ).count(),
            0
        )
        self.assertFalse(Person.objects.filter(pk=p1.pk).exists())

    def test_multiple_fk_to_same_model_combines_deletes(self):
        """
        Test that when a model has multiple foreign keys to the same parent,
        deleting the parent combines the DELETE queries.

        This is similar to the Entry -> User scenario in the issue:
        DELETE FROM entry WHERE created_by_id = :id OR updated_by_id = :id
        Instead of two separate DELETE queries.
        """
        # Create user and entries
        user = UserProfile.objects.create(username='testuser')
        entry1 = BlogEntry.objects.create(title='Entry 1', created_by=user, updated_by=user)
        entry2 = BlogEntry.objects.create(title='Entry 2', created_by=user, updated_by=user)

        # Verify initial state
        self.assertEqual(BlogEntry.objects.filter(created_by=user).count(), 2)
        self.assertEqual(BlogEntry.objects.filter(updated_by=user).count(), 2)

        # Delete user and count queries
        with CaptureQueriesContext(connection) as ctx:
            user.delete()

        # Count DELETE queries
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'].upper()]

        # There should be:
        # 1. One DELETE from blogentry (combined with OR for both FKs)
        # 2. One DELETE from userprofile table
        # Total: 2 DELETE queries instead of 3 (without optimization it would be 3:
        # one for created_by, one for updated_by, one for user)
        self.assertEqual(len(delete_queries), 2,
                        f"Expected 2 DELETE queries but got {len(delete_queries)}. "
                        f"Queries: {[q['sql'] for q in delete_queries]}")

        # Verify correctness - all entries should be deleted
        self.assertEqual(BlogEntry.objects.count(), 0)
        self.assertFalse(UserProfile.objects.filter(pk=user.pk).exists())

    def test_combined_deletes_preserve_correctness(self):
        """
        Test that combining deletes doesn't affect correctness -
        all related objects should still be deleted properly.
        """
        # Create M2M relationships
        t1 = M2MTo.objects.create()
        t2 = M2MTo.objects.create()
        f1 = M2MFrom.objects.create()
        f2 = M2MFrom.objects.create()

        f1.m2m.add(t1, t2)
        f2.m2m.add(t1)

        # Get the through model
        through_model = M2MFrom._meta.get_field('m2m').remote_field.through

        # Count relationships before deletion
        initial_count = through_model.objects.count()
        self.assertEqual(initial_count, 3)  # f1->t1, f1->t2, f2->t1

        # Delete t1 - should remove 2 relationships (f1->t1 and f2->t1)
        t1.delete()

        # Check that correct relationships were deleted
        self.assertEqual(through_model.objects.count(), 1)  # Only f1->t2 remains
        self.assertTrue(through_model.objects.filter(m2mfrom=f1, m2mto=t2).exists())

    def test_combined_deletes_reduce_query_count(self):
        """
        Test that combining deletes actually reduces the number of queries.
        This is the main optimization benefit.
        """
        # We'll create a scenario where we expect query combination
        # Using M2M relationships that should trigger fast deletes
        from_objs = [M2MFrom.objects.create() for _ in range(3)]
        to_obj = M2MTo.objects.create()

        # Create M2M relationships
        for from_obj in from_objs:
            from_obj.m2m.add(to_obj)

        # Delete the to_obj and count queries
        # The through table should have one DELETE query for all 3 relationships
        with CaptureQueriesContext(connection) as ctx:
            to_obj.delete()

        # Count DELETE queries
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'].upper()]

        # There should be:
        # 1. DELETE from m2m through table (for all relationships)
        # 2. DELETE from M2MTo table
        # Total: 2 DELETE queries
        self.assertEqual(len(delete_queries), 2,
                        f"Expected 2 DELETE queries but got {len(delete_queries)}")

    def test_no_combination_for_different_models(self):
        """
        Test that queries for different models are NOT combined.
        """
        # Create objects of different models
        r1 = R.objects.create()
        r2 = R.objects.create()

        t1 = M2MTo.objects.create()

        # These should remain as separate deletes since they're different models
        # Just verify they delete correctly
        with CaptureQueriesContext(connection) as ctx:
            r1.delete()
            r2.delete()
            t1.delete()

        # Each should have its own DELETE query
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'].upper()]
        # We expect at least 3 DELETE queries (one per object)
        self.assertGreaterEqual(len(delete_queries), 3)

    def test_single_queryset_not_modified(self):
        """
        Test that when there's only one queryset for a model,
        it's not unnecessarily modified.
        """
        # Create a simple deletion scenario with one FK
        to_obj = M2MTo.objects.create()
        from_obj = M2MFrom.objects.create()
        from_obj.m2m.add(to_obj)

        # Delete should work correctly even with single queryset
        with CaptureQueriesContext(connection) as ctx:
            from_obj.delete()

        # Verify deletion succeeded
        self.assertFalse(M2MFrom.objects.filter(pk=from_obj.pk).exists())

        # Should have DELETE queries (exact count depends on DB structure)
        delete_queries = [q for q in ctx.captured_queries if 'DELETE' in q['sql'].upper()]
        self.assertGreater(len(delete_queries), 0)
