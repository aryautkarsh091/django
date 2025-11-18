"""
Tests for ordering by self-referential foreign key _id fields.
Regression test for bug where ordering by a self-referential FK's _id field
incorrectly applies the related model's default ordering.
"""
from django.test import TestCase

from .models import RelatedModel, SelfRefModel


class SelfReferentialFKOrderingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create some test data
        root1 = SelfRefModel.objects.create(id=1, value=100)
        root2 = SelfRefModel.objects.create(id=2, value=200)
        child1 = SelfRefModel.objects.create(id=3, root=root1, value=300)
        child2 = SelfRefModel.objects.create(id=4, root=root2, value=400)

        RelatedModel.objects.create(id=1, record=child1, related_value=10)
        RelatedModel.objects.create(id=2, record=child2, related_value=20)
        RelatedModel.objects.create(id=3, record=root1, related_value=30)

    def test_order_by_self_ref_fk_id_field_ascending(self):
        """
        Ordering by record__root_id should order by the root_id field directly
        in ascending order, not apply the SelfRefModel's default ordering.
        """
        qs = RelatedModel.objects.filter(record__value__in=[100, 200, 300, 400])
        qs = qs.order_by("record__root_id")

        # Check that the SQL doesn't have unnecessary joins
        sql = str(qs.query)

        # Should only have one INNER JOIN (to orion_onemodel), not two
        self.assertEqual(sql.count('INNER JOIN'), 1)
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 0)

        # Should order by ASC, not DESC
        self.assertIn('ORDER BY', sql)
        self.assertIn('ASC', sql.split('ORDER BY')[1])
        # The default ordering should NOT be applied
        self.assertNotIn('DESC', sql.split('ORDER BY')[1])

    def test_order_by_self_ref_fk_id_field_descending(self):
        """
        Ordering by -record__root_id should order by the root_id field directly
        in descending order.
        """
        qs = RelatedModel.objects.filter(record__value__in=[100, 200, 300, 400])
        qs = qs.order_by("-record__root_id")

        sql = str(qs.query)

        # Should only have one INNER JOIN, not two
        self.assertEqual(sql.count('INNER JOIN'), 1)
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 0)

        # Should order by DESC
        self.assertIn('ORDER BY', sql)
        self.assertIn('DESC', sql.split('ORDER BY')[1])

    def test_order_by_self_ref_fk_full_path(self):
        """
        Ordering by record__root__id (full path) should work correctly.
        This is the workaround mentioned in the bug report.
        """
        qs = RelatedModel.objects.filter(record__value__in=[100, 200, 300, 400])
        qs = qs.order_by("record__root__id")

        sql = str(qs.query)

        # This should work correctly and order by ASC
        self.assertIn('ORDER BY', sql)
        self.assertIn('ASC', sql.split('ORDER BY')[1])

    def test_order_by_regular_fk_id_field(self):
        """
        For comparison: ordering by a regular (non-self-referential) FK's _id
        field should work without issues.
        """
        qs = RelatedModel.objects.all()
        qs = qs.order_by("record_id")

        sql = str(qs.query)

        # Should have no joins at all since we're ordering by a local field
        self.assertEqual(sql.count('JOIN'), 0)

        # Should order by ASC
        self.assertIn('ORDER BY', sql)
        self.assertIn('ASC', sql.split('ORDER BY')[1])

    def test_order_by_self_ref_fk_applies_default_ordering(self):
        """
        When ordering by a self-referential FK without the _id suffix,
        the default ordering of the related model should still be applied.
        """
        qs = RelatedModel.objects.filter(record__value__in=[100, 200, 300, 400])
        qs = qs.order_by("record__root")

        sql = str(qs.query)

        # Should have a LEFT OUTER JOIN since we're ordering by the related object
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 1)

        # Should apply the default ordering (DESC from SelfRefModel)
        self.assertIn('ORDER BY', sql)
        self.assertIn('DESC', sql.split('ORDER BY')[1])

    def test_values_list_with_self_ref_fk_id_ordering(self):
        """
        Test that values_list works correctly with self-referential FK _id ordering.
        """
        qs = RelatedModel.objects.filter(record__value__in=[100, 200, 300, 400])
        qs = qs.order_by("record__root_id")
        values = list(qs.values_list('id', flat=True))

        # Should execute without error
        self.assertIsInstance(values, list)
