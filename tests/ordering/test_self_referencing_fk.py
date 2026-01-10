"""
Test for self-referencing foreign key ordering bug.
"""
from django.db import models
from django.test import TestCase


class SelfRefModel(models.Model):
    """Model with self-referencing foreign key and default ordering."""
    class Meta:
        ordering = ("-id",)
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("self", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class RelatedModel(models.Model):
    """Model that references SelfRefModel."""
    class Meta:
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(SelfRefModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class SelfReferencingForeignKeyOrderingTests(TestCase):
    """Test ordering by self-referencing foreign key _id field."""

    @classmethod
    def setUpTestData(cls):
        # Create root records
        cls.root1 = SelfRefModel.objects.create(id=1, oneval=1)
        cls.root2 = SelfRefModel.objects.create(id=2, oneval=2)
        cls.root3 = SelfRefModel.objects.create(id=3, oneval=3)

        # Create child records referencing roots
        cls.child1 = SelfRefModel.objects.create(id=10, root=cls.root3, oneval=1)
        cls.child2 = SelfRefModel.objects.create(id=11, root=cls.root1, oneval=2)
        cls.child3 = SelfRefModel.objects.create(id=12, root=cls.root2, oneval=3)

        # Create related records
        cls.rel1 = RelatedModel.objects.create(record=cls.child1, twoval=100)
        cls.rel2 = RelatedModel.objects.create(record=cls.child2, twoval=200)
        cls.rel3 = RelatedModel.objects.create(record=cls.child3, twoval=300)

    def test_order_by_self_ref_fk_id_field(self):
        """
        Test that ordering by a self-referencing FK's _id field works correctly.

        The bug is that order_by("record__root_id") incorrectly:
        1. Creates an unnecessary LEFT OUTER JOIN
        2. Uses DESC ordering from the model's Meta.ordering instead of ASC
        """
        qs = RelatedModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        # Check the SQL query
        sql = str(qs.query)

        # Should NOT have "ORDER BY T3" (indicating unnecessary join)
        self.assertNotIn('T3', sql,
                        "Query should not create an unnecessary join alias T3")

        # Should order by ASC, not DESC
        # The bug causes it to order DESC due to model's ordering = ("-id",)
        self.assertIn('ASC', sql, "Query should order by ASC")
        self.assertNotIn('DESC', sql, "Query should not order by DESC")

        # Should only have one INNER JOIN, not INNER JOIN + LEFT OUTER JOIN
        self.assertEqual(sql.count('INNER JOIN'), 1,
                        "Query should have exactly one INNER JOIN")
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 0,
                        "Query should not have any LEFT OUTER JOIN")

        # Verify the actual ordering
        results = list(qs.values_list('record__root_id', flat=True))
        # Should be ordered by root_id ascending: [1, 2, 3]
        self.assertEqual(results, [1, 2, 3],
                        "Results should be ordered by root_id ascending")

    def test_order_by_self_ref_fk_id_field_descending(self):
        """
        Test that explicit descending order works correctly.

        The bug causes -record__root_id to produce ASC instead of DESC.
        """
        qs = RelatedModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        sql = str(qs.query)

        # Should order by DESC
        self.assertIn('DESC', sql, "Query should order by DESC")

        # Verify the actual ordering
        results = list(qs.values_list('record__root_id', flat=True))
        # Should be ordered by root_id descending: [3, 2, 1]
        self.assertEqual(results, [3, 2, 1],
                        "Results should be ordered by root_id descending")

    def test_order_by_self_ref_fk_double_underscore_id(self):
        """
        Test that ordering by record__root__id (double underscore) works.

        This is a workaround that should produce correct SQL.
        """
        qs = RelatedModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        sql = str(qs.query)

        # This workaround should produce optimal SQL
        self.assertEqual(sql.count('INNER JOIN'), 1,
                        "Query should have exactly one INNER JOIN")
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 0,
                        "Query should not have any LEFT OUTER JOIN")

        # Verify the actual ordering
        results = list(qs.values_list('record__root_id', flat=True))
        self.assertEqual(results, [1, 2, 3],
                        "Results should be ordered by root_id ascending")

    def test_order_by_self_ref_fk_field_without_id_suffix(self):
        """
        Test that ordering by the FK field without _id suffix (record__root)
        correctly applies the related model's default ordering.
        """
        qs = RelatedModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root")

        sql = str(qs.query)

        # When ordering by the FK field itself (not _id), it should apply
        # the related model's default ordering (which is "-id" for SelfRefModel)
        # This means it should create a LEFT OUTER JOIN and order by DESC
        self.assertIn('LEFT OUTER JOIN', sql,
                     "Query should have LEFT OUTER JOIN when ordering by FK field")
        self.assertIn('DESC', sql,
                     "Query should order by DESC (from model's Meta.ordering)")

    def test_order_by_regular_fk_id_field(self):
        """
        Test that ordering by record_id (a regular FK's _id field) works correctly.
        """
        qs = RelatedModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record_id")

        sql = str(qs.query)

        # Ordering by record_id should not create any joins
        self.assertEqual(sql.count('JOIN'), 1,
                        "Query should have only the filter's INNER JOIN")
        self.assertIn('ASC', sql, "Query should order by ASC")

        # Verify the actual ordering
        results = list(qs.values_list('record_id', flat=True))
        self.assertEqual(results, [10, 11, 12],
                        "Results should be ordered by record_id ascending")
