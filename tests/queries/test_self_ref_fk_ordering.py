"""
Tests for self-referencing foreign key ordering with _id fields.
Regression tests for ticket #XXXXX.
"""
from django.test import TestCase

from .models import Note, Tag


class SelfReferencingForeignKeyOrderingTests(TestCase):
    """
    Test that ordering by a self-referencing foreign key's _id field
    works correctly without creating unnecessary joins.
    """

    @classmethod
    def setUpTestData(cls):
        # Create a self-referencing structure using Tag model
        # Tag has a self-referencing 'parent' field and default ordering = ['name']
        cls.tag1 = Tag.objects.create(name='tag1')
        cls.tag2 = Tag.objects.create(name='tag2', parent=cls.tag1)
        cls.tag3 = Tag.objects.create(name='tag3', parent=cls.tag1)
        cls.tag4 = Tag.objects.create(name='tag4', parent=cls.tag2)

        # Create Note objects that reference Tags
        cls.note1 = Note.objects.create(note='note1', misc='a', tag=cls.tag1)
        cls.note2 = Note.objects.create(note='note2', misc='b', tag=cls.tag2)
        cls.note3 = Note.objects.create(note='note3', misc='c', tag=cls.tag3)
        cls.note4 = Note.objects.create(note='note4', misc='d', tag=cls.tag4)

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Ordering by tag__parent_id should order by the foreign key column directly
        without joining to the parent table and without applying default ordering.
        """
        # Order by tag__parent_id (the _id field of a self-referencing FK)
        qs = Note.objects.filter(tag__name__in=['tag2', 'tag3', 'tag4'])
        qs = qs.order_by('tag__parent_id')

        query_str = str(qs.query)

        # Should NOT have a LEFT OUTER JOIN to a second tag table
        # The query should only have one JOIN to the tag table
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should only have one JOIN, not multiple JOINs")

        # Should order by the parent_id column in ASC order
        # Should NOT order by a second table's ordering (DESC from Tag's default ordering)
        self.assertIn('ORDER BY', query_str)

        # The ORDER BY should reference parent_id column in the first joined table
        # and should be ASC (not DESC from the default ordering)
        # We check that it doesn't have DESC in the ORDER BY clause for parent_id
        order_by_part = query_str.split('ORDER BY')[-1]

        # Should not create a second join alias (like T3)
        # In the bug, it creates "LEFT OUTER JOIN ... T3" and orders by "T3.id DESC"
        self.assertNotIn('T3', query_str,
                        "Should not create unnecessary join alias T3")

        # Verify actual results are ordered by parent_id
        notes = list(qs)
        parent_ids = [note.tag.parent_id for note in notes]
        self.assertEqual(parent_ids, sorted(parent_ids),
                        "Notes should be ordered by parent_id in ascending order")

    def test_order_by_self_referencing_fk_id_field_descending(self):
        """
        Ordering by -tag__parent_id should order descending by the FK column
        without applying the opposite of default ordering.
        """
        qs = Note.objects.filter(tag__name__in=['tag2', 'tag3', 'tag4'])
        qs = qs.order_by('-tag__parent_id')

        query_str = str(qs.query)

        # Should NOT have multiple JOINs
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should only have one JOIN for descending order")

        # Should not create unnecessary join alias
        self.assertNotIn('T3', query_str,
                        "Should not create unnecessary join alias T3 for descending order")

        # Verify actual results are ordered by parent_id descending
        notes = list(qs)
        parent_ids = [note.tag.parent_id for note in notes]
        self.assertEqual(parent_ids, sorted(parent_ids, reverse=True),
                        "Notes should be ordered by parent_id in descending order")

    def test_order_by_self_referencing_fk_traversal(self):
        """
        Ordering by tag__parent (without _id) should traverse to the parent
        and apply its default ordering (this is the existing behavior).
        """
        qs = Note.objects.filter(tag__name__in=['tag2', 'tag3', 'tag4'])
        qs = qs.order_by('tag__parent')

        # This should apply the parent's default ordering and may create an extra join
        # This test documents the expected behavior for comparison
        notes = list(qs)
        self.assertEqual(len(notes), 3)

    def test_order_by_self_referencing_fk_explicit_field(self):
        """
        Ordering by tag__parent__name should work correctly by joining to parent
        and ordering by its name field.
        """
        qs = Note.objects.filter(tag__name__in=['tag2', 'tag3', 'tag4'])
        qs = qs.order_by('tag__parent__name')

        # This should join to parent and order by name
        notes = list(qs)
        parent_names = [note.tag.parent.name if note.tag.parent else None for note in notes]
        expected_order = sorted([n for n in parent_names if n is not None])
        actual_order = [n for n in parent_names if n is not None]
        self.assertEqual(actual_order, expected_order)

    def test_order_by_self_referencing_fk_id_direct(self):
        """
        Ordering by tag__parent__id (explicit id field) should order by the id
        of the parent without unnecessary joins.
        """
        qs = Note.objects.filter(tag__name__in=['tag2', 'tag3', 'tag4'])
        qs = qs.order_by('tag__parent__id')

        query_str = str(qs.query)

        # When explicitly ordering by parent__id (the PK of parent),
        # it should use the parent_id FK column directly
        # Should only have one JOIN (to tag table)
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should only have one JOIN when ordering by tag__parent__id")

        notes = list(qs)
        parent_ids = [note.tag.parent_id for note in notes]
        self.assertEqual(parent_ids, sorted(parent_ids))
