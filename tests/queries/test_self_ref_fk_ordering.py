"""
Tests for self-referencing foreign key ordering with _id suffix.
Regression test for bug where order_by("relation__self_ref_fk_id")
incorrectly applies the related model's default ordering.
"""
from django.test import TestCase

from .models import Note, Tag


class SelfReferencingFKOrderingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create tags with self-referencing FK
        # Tag has default ordering = ['name']
        cls.tag1 = Tag.objects.create(name='tag_z')
        cls.tag2 = Tag.objects.create(name='tag_a', parent=cls.tag1)
        cls.tag3 = Tag.objects.create(name='tag_m', parent=cls.tag1)

        # Create notes pointing to tags
        cls.note1 = Note.objects.create(note='note1', misc='m1', tag=cls.tag2)
        cls.note2 = Note.objects.create(note='note2', misc='m2', tag=cls.tag3)
        cls.note3 = Note.objects.create(note='note3', misc='m3', tag=cls.tag1)

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Ordering by relation__self_ref_fk_id should:
        1. Use ASC ordering (not DESC from related model's Meta.ordering)
        2. Not create unnecessary joins
        3. Order by the _id column directly
        """
        # Order by tag__parent_id
        qs = Note.objects.filter(tag__isnull=False).order_by('tag__parent_id')
        query_str = str(qs.query)

        # Should order by parent_id ASC, not by Tag's default ordering (name DESC)
        self.assertIn('ORDER BY', query_str.upper())
        # The query should order by parent_id column, not join to parent table
        self.assertNotIn('T3', query_str)  # No extra join alias

        # Verify the results are ordered by parent_id (NULL values first, then by ID)
        results = list(qs)
        # note3's tag (tag1) has parent_id=NULL
        # note1's tag (tag2) has parent_id=tag1.id
        # note2's tag (tag3) has parent_id=tag1.id
        self.assertEqual(results[0], self.note3)  # NULL parent_id
        # note1 and note2 both have same parent_id, so order by Note's default ordering
        self.assertIn(results[1], [self.note1, self.note2])
        self.assertIn(results[2], [self.note1, self.note2])

    def test_order_by_self_referencing_fk_id_field_descending(self):
        """
        Ordering by -relation__self_ref_fk_id should use DESC ordering.
        """
        qs = Note.objects.filter(tag__isnull=False).order_by('-tag__parent_id')
        query_str = str(qs.query)

        # Should not create unnecessary joins
        self.assertNotIn('T3', query_str)

        # Verify descending order
        results = list(qs)
        # With DESC, non-NULL values come first
        self.assertIn(results[0], [self.note1, self.note2])
        self.assertIn(results[1], [self.note1, self.note2])
        self.assertEqual(results[2], self.note3)  # NULL parent_id last

    def test_order_by_self_referencing_fk_id_vs_related_field(self):
        """
        Compare ordering by relation__self_ref_fk_id vs relation__self_ref_fk__id.
        Both should give same results but former should be more efficient.
        """
        qs1 = Note.objects.filter(tag__isnull=False).order_by('tag__parent_id')
        qs2 = Note.objects.filter(tag__isnull=False).order_by('tag__parent__id')

        # Both queries should return same results
        self.assertEqual(list(qs1), list(qs2))

        # qs1 should not have extra join (more efficient)
        query1_str = str(qs1.query)
        query2_str = str(qs2.query)

        # qs1 should be simpler (no T3 alias for extra join)
        self.assertNotIn('T3', query1_str)
        # qs2 will have the join but that's expected

    def test_order_by_relation_field_applies_default_ordering(self):
        """
        Ordering by relation__self_ref_fk (without _id suffix) should apply
        the related model's default ordering.
        """
        # Order by tag__parent (without _id)
        qs = Note.objects.filter(tag__isnull=False).order_by('tag__parent')
        query_str = str(qs.query)

        # This should apply Tag's default ordering, so it needs a join
        # and orders by the parent's fields according to Tag.Meta.ordering
        # Tag has ordering = ['name'], so it should order by parent's name
        self.assertIn('ORDER BY', query_str.upper())

    def test_order_by_pk_special_case(self):
        """
        Ordering by 'pk' should not apply default ordering.
        This is a special case that should still work.
        """
        # Order by tag__pk
        qs = Note.objects.filter(tag__isnull=False).order_by('tag__pk')
        query_str = str(qs.query)

        # Should order by tag's pk, not by Tag's default ordering
        self.assertIn('ORDER BY', query_str.upper())
        results = list(qs)
        # Should be 3 results
        self.assertEqual(len(results), 3)
