"""
Test for self-referencing foreign key ordering bug
"""
from django.test import TestCase

from .models import Note, OneModel, Tag, TwoModel


class SelfReferenceOrderingTests(TestCase):
    """
    Test that ordering by a self-referencing foreign key's _id field
    doesn't create unnecessary joins or apply default ordering.
    """

    def test_order_by_self_reference_id_field(self):
        """
        Ordering by record__root_id should:
        1. Not create an unnecessary LEFT OUTER JOIN
        2. Order ASC (not DESC from default ordering)
        3. Use the direct column reference
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        query_str = str(qs.query)

        # Should have only one JOIN (INNER JOIN for record)
        # Should NOT have a LEFT OUTER JOIN
        self.assertIn('INNER JOIN', query_str)
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should have exactly one JOIN, not two")

        # Should order by ASC (not DESC from default ordering)
        self.assertIn('ORDER BY', query_str)
        # The default ordering DESC should not be applied
        self.assertNotIn('DESC', query_str.split('ORDER BY')[1],
                        "Should not have DESC ordering from default model ordering")

    def test_order_by_self_reference_id_field_descending(self):
        """
        Ordering by -record__root_id should order DESC.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        query_str = str(qs.query)

        # Should have only one JOIN
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should have exactly one JOIN, not two")

        # Should order by DESC
        self.assertIn('DESC', query_str.split('ORDER BY')[1],
                     "Should have DESC ordering when - prefix is used")

    def test_order_by_self_reference_full_path(self):
        """
        Ordering by record__root__id (full path) should work correctly.
        This is the workaround mentioned in the bug report.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        query_str = str(qs.query)

        # Should have only one JOIN
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should have exactly one JOIN")

        # Should order by ASC
        self.assertIn('ORDER BY', query_str)
        self.assertIn('ASC', query_str.split('ORDER BY')[1],
                     "Should have ASC ordering")

    def test_tag_parent_id_ordering(self):
        """
        Test with the existing Tag model (has self-referencing parent field with ordering).
        This ensures the fix works with existing models in the test suite.
        """
        # Tag has Meta: ordering = ['name']
        # parent is a self-referencing ForeignKey
        qs = Note.objects.filter(tag__name__in=['t1', 't2'])
        qs = qs.order_by('tag__parent_id')

        query_str = str(qs.query)

        # Should have only one JOIN (for tag)
        # Should NOT create an extra join for parent
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should have exactly one JOIN for tag, not an extra one for parent")

        # Should order by ASC, not by the default ordering of Tag
        self.assertIn('ORDER BY', query_str)
        order_part = query_str.split('ORDER BY')[1]
        self.assertNotIn('name', order_part,
                        "Should not use Tag's default ordering by name")
        # parent_id should be in the ordering (as a column reference)
        self.assertIn('parent_id', order_part,
                     "Should order by parent_id column")
