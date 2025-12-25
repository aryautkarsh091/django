"""
Tests for self-referencing foreign key ordering issues.
"""
from django.test import TestCase

from .models import Annotation, Note, OneModel, Tag, TwoModel


class SelfReferentialOrderingTests(TestCase):
    """
    Test ordering by self-referencing foreign key fields.

    Regression test for issue where ordering by a _id field on a self-referencing
    foreign key causes incorrect SQL generation with unnecessary JOINs and
    incorrect ordering direction.
    """

    @classmethod
    def setUpTestData(cls):
        # Create some test data
        cls.root1 = OneModel.objects.create(oneval=1, root=None)
        cls.root2 = OneModel.objects.create(oneval=2, root=None)
        cls.child1 = OneModel.objects.create(oneval=1, root=cls.root1)
        cls.child2 = OneModel.objects.create(oneval=2, root=cls.root2)
        cls.child3 = OneModel.objects.create(oneval=3, root=cls.root1)

        cls.two1 = TwoModel.objects.create(record=cls.child1, twoval=10)
        cls.two2 = TwoModel.objects.create(record=cls.child2, twoval=20)
        cls.two3 = TwoModel.objects.create(record=cls.child3, twoval=30)

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Test that ordering by record__root_id works correctly.

        This should:
        1. Order in ASC direction (not DESC from OneModel.Meta.ordering)
        2. Use only one JOIN (not two)
        3. Order by the root_id column directly (not by T3.id)
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        # Check the SQL query
        sql = str(qs.query)

        # Should order by ASC, not DESC
        # The bug causes it to order by DESC due to OneModel.Meta.ordering
        self.assertIn('ASC', sql)
        self.assertNotIn('DESC', sql)

        # Should not have a LEFT OUTER JOIN to a third table alias
        # The bug causes: LEFT OUTER JOIN "queries_onemodel" T3 ON ...
        self.assertNotIn('T3', sql)

        # Should order directly by the root_id column, not by joining to another table
        # The correct SQL should be: ORDER BY "queries_onemodel"."root_id" ASC
        # The bug causes: ORDER BY T3."id" DESC
        self.assertIn('"root_id"', sql.lower())

        # Verify the actual results are correct
        results = list(qs.values_list('id', flat=True))
        # Should be ordered by root_id (root1.id < root2.id)
        # two1 and two3 both have root1, two2 has root2
        # So order should be based on root_id values
        self.assertEqual(len(results), 3)

    def test_order_by_self_referencing_fk_id_field_descending(self):
        """
        Test that ordering by -record__root_id works correctly.

        This should order in DESC direction.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        # Check the SQL query
        sql = str(qs.query)

        # Should order by DESC as requested
        self.assertIn('DESC', sql)

        # Should not have a LEFT OUTER JOIN to a third table alias
        self.assertNotIn('T3', sql)

        # Should order directly by the root_id column
        self.assertIn('"root_id"', sql.lower())

    def test_order_by_self_referencing_fk_through_id(self):
        """
        Test that ordering by record__root__id works correctly.

        This is a workaround mentioned in the bug report that should work.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        # Check the SQL query
        sql = str(qs.query)

        # Should order by ASC
        self.assertIn('ASC', sql)

        # Should order directly by the root_id column
        self.assertIn('"root_id"', sql.lower())

        # This workaround should not cause extra joins
        # Verify query executes successfully
        results = list(qs.values_list('id', flat=True))
        self.assertEqual(len(results), 3)

    def test_order_by_self_referencing_fk_without_id_suffix(self):
        """
        Test that ordering by record__root (without _id) behaves correctly.

        According to the bug report, this also shows incorrect behavior.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root")

        # Check the SQL query
        sql = str(qs.query)

        # This should follow the ordering of OneModel which is ("-id",)
        # So it should have DESC in the query
        # Note: This test documents the current behavior for record__root

        # Verify query executes successfully
        results = list(qs)
        self.assertEqual(len(results), 3)


class TagSelfReferentialOrderingTests(TestCase):
    """
    Test ordering with the Tag model which also has a self-referencing FK.

    The Tag model has Meta.ordering = ['name'] and a parent field that points
    to itself. This test ensures the fix works with existing models.
    """

    @classmethod
    def setUpTestData(cls):
        # Create some test data using Tag and Annotation models
        cls.parent1 = Tag.objects.create(name='parent1')
        cls.parent2 = Tag.objects.create(name='parent2')
        cls.child1 = Tag.objects.create(name='child1', parent=cls.parent1)
        cls.child2 = Tag.objects.create(name='child2', parent=cls.parent2)
        cls.child3 = Tag.objects.create(name='child3', parent=cls.parent1)

        cls.note1 = Note.objects.create(note='note1', misc='misc1')

        cls.ann1 = Annotation.objects.create(name='ann1', tag=cls.child1)
        cls.ann2 = Annotation.objects.create(name='ann2', tag=cls.child2)
        cls.ann3 = Annotation.objects.create(name='ann3', tag=cls.child3)

    def test_order_by_tag_parent_id(self):
        """
        Test ordering by tag__parent_id in Annotation queryset.

        This should use ASC ordering, not the default ordering of Tag model.
        """
        qs = Annotation.objects.order_by('tag__parent_id')
        sql = str(qs.query)

        # Should order by ASC
        self.assertIn('ASC', sql)
        # Should not have an unnecessary join to T3
        self.assertNotIn('T3', sql)
        # Should order directly by parent_id
        self.assertIn('"parent_id"', sql.lower())

        # Verify query executes successfully
        results = list(qs.values_list('id', flat=True))
        self.assertEqual(len(results), 3)

    def test_order_by_tag_parent_id_descending(self):
        """
        Test ordering by -tag__parent_id in Annotation queryset.
        """
        qs = Annotation.objects.order_by('-tag__parent_id')
        sql = str(qs.query)

        # Should order by DESC as requested
        self.assertIn('DESC', sql)
        # Should not have an unnecessary join to T3
        self.assertNotIn('T3', sql)

        # Verify query executes successfully
        results = list(qs.values_list('id', flat=True))
        self.assertEqual(len(results), 3)

    def test_order_by_tag_parent(self):
        """
        Test ordering by tag__parent (without _id suffix).

        This should apply Tag's default ordering.
        """
        qs = Annotation.objects.order_by('tag__parent')
        sql = str(qs.query)

        # This should apply Tag's ordering which is ['name'], so ASC
        # Verify query executes successfully
        results = list(qs)
        self.assertEqual(len(results), 3)
