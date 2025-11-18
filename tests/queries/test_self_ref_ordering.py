"""
Test for self-referencing FK ordering bug.
"""
from django.test import TestCase

from .models import Tag, Note, NamedCategory


class SelfReferencingFKOrderingTests(TestCase):
    """Test ordering by _id field of self-referencing FK."""

    @classmethod
    def setUpTestData(cls):
        cls.category = NamedCategory.objects.create(name='cat1')
        cls.t1 = Tag.objects.create(name='t1', category=cls.category)
        cls.t2 = Tag.objects.create(name='t2', parent=cls.t1, category=cls.category)
        cls.t3 = Tag.objects.create(name='t3', parent=cls.t1, category=cls.category)

        cls.n1 = Note.objects.create(note='n1', tag=cls.t1)
        cls.n2 = Note.objects.create(note='n2', tag=cls.t2)
        cls.n3 = Note.objects.create(note='n3', tag=cls.t3)

    def test_order_by_foreign_key_id_field_no_extra_join(self):
        """
        Ordering by tag__parent_id should not create an extra join.
        It should order by the parent_id column directly from the Tag table.
        """
        qs = Note.objects.filter(tag__name__in=['t2', 't3'])
        qs = qs.order_by("tag__parent_id")

        sql = str(qs.query)

        # Should have only one JOIN (to Tag table)
        # Not two JOINs (Tag + another Tag for parent)
        join_count = sql.count('JOIN')
        self.assertEqual(join_count, 1,
                        f"Expected 1 JOIN but got {join_count}. SQL: {sql}")

        # Should order ASC, not DESC (Tag has ordering = ['name'] with DESC)
        self.assertIn('ASC', sql, f"Expected ASC ordering. SQL: {sql}")
        self.assertNotIn('DESC', sql, f"Should not have DESC ordering. SQL: {sql}")

    def test_order_by_foreign_key_field_joins_to_model(self):
        """
        Ordering by tag__parent (without _id) should join to parent
        and apply the parent's default ordering.
        """
        qs = Note.objects.filter(tag__name__in=['t2', 't3'])
        qs = qs.order_by("tag__parent")

        sql = str(qs.query)

        # This should have 2 JOINs and use parent's default ordering
        join_count = sql.count('JOIN')
        self.assertEqual(join_count, 2,
                        f"Expected 2 JOINs for tag__parent. SQL: {sql}")

    def test_order_by_foreign_key_id_descending(self):
        """
        Ordering by -tag__parent_id should order descending by parent_id.
        """
        qs = Note.objects.filter(tag__name__in=['t2', 't3'])
        qs = qs.order_by("-tag__parent_id")

        sql = str(qs.query)

        # Should have only one JOIN
        join_count = sql.count('JOIN')
        self.assertEqual(join_count, 1,
                        f"Expected 1 JOIN but got {join_count}. SQL: {sql}")

        # Should order DESC (our explicit request)
        self.assertIn('DESC', sql, f"Expected DESC ordering. SQL: {sql}")

    def test_order_by_non_self_referencing_fk_id(self):
        """
        Ordering by tag__category_id (non-self-referencing FK) should also
        work correctly and not create an extra join.
        """
        qs = Note.objects.filter(tag__name__in=['t2', 't3'])
        qs = qs.order_by("tag__category_id")

        sql = str(qs.query)

        # Should have only one JOIN (to Tag table)
        join_count = sql.count('JOIN')
        self.assertEqual(join_count, 1,
                        f"Expected 1 JOIN but got {join_count}. SQL: {sql}")

        # Should order by category_id ASC
        self.assertIn('ASC', sql, f"Expected ASC ordering. SQL: {sql}")

    def test_order_by_relation_field_vs_id_field(self):
        """
        Test that ordering by a relation field (tag__parent) vs its _id field
        (tag__parent_id) produces different results.
        """
        # With tag__parent - should use parent's default ordering (name ASC)
        qs1 = Note.objects.filter(tag__parent__isnull=False).order_by("tag__parent")
        sql1 = str(qs1.query)

        # With tag__parent_id - should order by parent_id directly
        qs2 = Note.objects.filter(tag__parent__isnull=False).order_by("tag__parent_id")
        sql2 = str(qs2.query)

        # Different SQL queries
        self.assertNotEqual(sql1, sql2)

        # qs1 should have 2 JOINs (Tag + parent Tag)
        self.assertEqual(sql1.count('JOIN'), 2)

        # qs2 should have 1 JOIN (just Tag)
        self.assertEqual(sql2.count('JOIN'), 1)
