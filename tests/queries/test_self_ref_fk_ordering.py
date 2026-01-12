"""
Regression test for ordering by self-referencing foreign key _id fields.

When ordering by a self-referencing foreign key's _id field (e.g., "record__root_id"),
Django should recognize that we're explicitly referencing the FK column and not apply
the related model's default ordering or create unnecessary JOINs.
"""
from django.db import connection
from django.test import TestCase

from .models import Note, Tag


class SelfReferencingForeignKeyOrderingTests(TestCase):
    """
    Tests for ordering by self-referencing foreign key _id fields.

    Regression test for the bug where ordering by a self-referencing FK's _id field
    would incorrectly apply the related model's default ordering and create an
    unnecessary additional JOIN.
    """

    @classmethod
    def setUpTestData(cls):
        # Create tags with self-referencing parent relationships
        # Tag has: parent = ForeignKey('self', ...) and ordering = ['name']
        cls.parent_tag1 = Tag.objects.create(name='Parent1')
        cls.parent_tag2 = Tag.objects.create(name='Parent2')
        cls.child_tag1 = Tag.objects.create(name='Child1', parent=cls.parent_tag1)
        cls.child_tag2 = Tag.objects.create(name='Child2', parent=cls.parent_tag2)
        cls.child_tag3 = Tag.objects.create(name='Child3', parent=cls.parent_tag1)

        # Create notes linked to the child tags
        cls.note1 = Note.objects.create(note='Note1', misc='misc1', tag=cls.child_tag1)
        cls.note2 = Note.objects.create(note='Note2', misc='misc2', tag=cls.child_tag2)
        cls.note3 = Note.objects.create(note='Note3', misc='misc3', tag=cls.child_tag3)

    def test_order_by_self_ref_fk_id_field(self):
        """
        Ordering by a self-referencing FK's _id field should use a single JOIN
        and respect the specified order direction (not the model's default ordering).

        The bug was that order_by('tag__parent_id') would:
        1. Create an extra JOIN to the Tag table (T3 alias)
        2. Order by T3.name instead of parent_id
        3. Apply Tag's default ordering (DESC) instead of the requested ASC
        """
        # Order by tag__parent_id (self-referencing FK's _id field)
        qs = Note.objects.filter(tag__parent__isnull=False).order_by('tag__parent_id')
        query_str = str(qs.query)

        with connection.cursor() as cursor:
            cursor.execute(str(qs.query))
            # Just verify the query executes without error

        # Should only have ONE join to queries_tag (for the filter and ordering)
        # Should NOT have a second JOIN to queries_tag with an alias like T3
        join_count = query_str.count('JOIN "queries_tag"')
        self.assertEqual(
            join_count, 1,
            f"Expected 1 JOIN but found {join_count}. Query: {query_str}"
        )

        # The ORDER BY should be on parent_id, not on the parent's name field
        # The ordering should be ASC (not DESC from Tag's default ordering)
        order_by_start = query_str.find('ORDER BY')
        if order_by_start != -1:
            order_by_clause = query_str[order_by_start:]
            # Should order by parent_id
            self.assertIn(
                'parent_id', order_by_clause.lower(),
                f"Expected ordering by parent_id. Query: {query_str}"
            )
            # Should be ASC (not applying Tag's default DESC ordering)
            self.assertIn(
                'ASC', order_by_clause,
                f"Expected ASC ordering. Query: {query_str}"
            )

    def test_order_by_self_ref_fk_id_field_desc(self):
        """
        Ordering by a self-referencing FK's _id field with DESC should properly
        apply descending order (not invert the model's default ordering).

        The bug was that order_by('-tag__parent_id') would result in ASC ordering
        because it was inverting Tag's default DESC ordering.
        """
        qs = Note.objects.filter(tag__parent__isnull=False).order_by('-tag__parent_id')
        query_str = str(qs.query)

        # Should only have ONE join
        join_count = query_str.count('JOIN "queries_tag"')
        self.assertEqual(
            join_count, 1,
            f"Expected 1 JOIN but found {join_count}. Query: {query_str}"
        )

        # The ORDER BY should be DESC as requested
        order_by_start = query_str.find('ORDER BY')
        if order_by_start != -1:
            order_by_clause = query_str[order_by_start:]
            self.assertIn(
                'DESC', order_by_clause,
                f"Expected DESC ordering. Query: {query_str}"
            )

    def test_order_by_self_ref_fk_without_id_suffix(self):
        """
        Ordering by a self-referencing FK field without _id suffix should
        apply the related model's default ordering (if any).

        This is the expected behavior: order_by('tag__parent') should apply
        Tag's default ordering, which requires an additional JOIN.
        """
        qs = Note.objects.filter(tag__parent__isnull=False).order_by('tag__parent')
        query_str = str(qs.query)

        # When ordering by the relation (not the _id), Django should apply
        # the related model's default ordering, which may require additional JOINs
        # This is the correct and expected behavior.
        join_count = query_str.count('JOIN "queries_tag"')

        # Should have 2 JOINs when ordering by the relation itself
        # (one for the filter, one for ordering by the parent's fields)
        self.assertEqual(
            join_count, 2,
            f"Expected 2 JOINs when ordering by relation. Query: {query_str}"
        )

    def test_order_by_self_ref_fk_then_id(self):
        """
        Ordering by self-referencing FK followed by __id (e.g., 'tag__parent__id')
        should work correctly.
        """
        qs = Note.objects.filter(tag__parent__isnull=False).order_by('tag__parent__id')
        query_str = str(qs.query)

        # This should only create 1 JOIN
        join_count = query_str.count('JOIN "queries_tag"')
        self.assertEqual(
            join_count, 1,
            f"Expected 1 JOIN but found {join_count}. Query: {query_str}"
        )

        # Should be ASC ordering
        order_by_start = query_str.find('ORDER BY')
        if order_by_start != -1:
            order_by_clause = query_str[order_by_start:]
            self.assertIn(
                'ASC', order_by_clause,
                f"Expected ASC ordering. Query: {query_str}"
            )

    def test_actual_results_ordering(self):
        """
        Verify that the ordering actually produces correct results.
        """
        # Order by parent_id ascending
        notes_asc = list(
            Note.objects.filter(tag__parent__isnull=False)
            .order_by('tag__parent_id')
            .values_list('note', 'tag__parent_id')
        )

        # Verify results are ordered by parent_id
        parent_ids_asc = [parent_id for _, parent_id in notes_asc]
        self.assertEqual(
            parent_ids_asc,
            sorted(parent_ids_asc),
            "Notes should be ordered by parent_id ascending"
        )

        # Order by parent_id descending
        notes_desc = list(
            Note.objects.filter(tag__parent__isnull=False)
            .order_by('-tag__parent_id')
            .values_list('note', 'tag__parent_id')
        )

        # Verify results are ordered by parent_id descending
        parent_ids_desc = [parent_id for _, parent_id in notes_desc]
        self.assertEqual(
            parent_ids_desc,
            sorted(parent_ids_desc, reverse=True),
            "Notes should be ordered by parent_id descending"
        )
