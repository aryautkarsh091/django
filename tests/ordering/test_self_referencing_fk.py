"""
Tests for ordering by self-referencing foreign key _id fields.
"""
from django.db import models
from django.test import TestCase


class OneModel(models.Model):
    class Meta:
        ordering = ("-id",)
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("self", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class TwoModel(models.Model):
    class Meta:
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class SelfReferencingFKOrderingTests(TestCase):
    """
    Test ordering by self-referencing foreign key _id fields.

    When ordering by a _id field of a self-referencing foreign key,
    Django should use the FK column directly, not join to the related
    table and apply its default ordering.
    """

    @classmethod
    def setUpTestData(cls):
        # Create OneModel instances with a tree structure
        cls.root1 = OneModel.objects.create(id=100, root=None, oneval=1)
        cls.root2 = OneModel.objects.create(id=200, root=None, oneval=2)
        cls.child1 = OneModel.objects.create(id=150, root=cls.root1, oneval=1)
        cls.child2 = OneModel.objects.create(id=250, root=cls.root2, oneval=2)
        cls.child3 = OneModel.objects.create(id=175, root=cls.root1, oneval=3)

        # Create TwoModel instances
        cls.two1 = TwoModel.objects.create(record=cls.child1, twoval=10)
        cls.two2 = TwoModel.objects.create(record=cls.child2, twoval=20)
        cls.two3 = TwoModel.objects.create(record=cls.child3, twoval=30)

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Ordering by record__root_id should order by the root_id column directly
        in ascending order, not apply the related model's default ordering.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        # Get the SQL to verify it's correct
        sql = str(qs.query)

        # Should order by root_id ASC, not DESC
        # Should NOT have an extra LEFT OUTER JOIN
        self.assertIn('ASC', sql.upper())
        self.assertNotIn('DESC', sql.upper())

        # Check the actual ordering - should be by root_id ascending
        # child1.root_id = 100, child3.root_id = 100, child2.root_id = 200
        results = list(qs)
        self.assertEqual(results[0], self.two1)  # root_id = 100
        self.assertEqual(results[1], self.two3)  # root_id = 100
        self.assertEqual(results[2], self.two2)  # root_id = 200

    def test_order_by_self_referencing_fk_id_field_desc(self):
        """
        Ordering by -record__root_id should order by the root_id column
        in descending order.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        sql = str(qs.query)

        # Should order by root_id DESC
        # Should NOT have an extra LEFT OUTER JOIN
        self.assertIn('DESC', sql.upper())

        # Check the actual ordering - should be by root_id descending
        results = list(qs)
        self.assertEqual(results[0], self.two2)  # root_id = 200
        # two1 and two3 both have root_id = 100, order between them is undefined

    def test_order_by_self_referencing_fk_related_field(self):
        """
        Ordering by record__root (without _id) should follow the related
        model's default ordering.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root")

        sql = str(qs.query)

        # When ordering by the relation itself (not _id), it should use
        # the related model's ordering, which is ("-id",) for OneModel
        # So it should order DESC
        self.assertIn('DESC', sql.upper())

    def test_order_by_fk_id_no_extra_join(self):
        """
        Ordering by record__root_id should not create an extra join to
        the OneModel table beyond what's needed for the filter.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        sql = str(qs.query)

        # Count the number of joins - should only have one INNER JOIN
        # from TwoModel to OneModel, no LEFT OUTER JOIN
        self.assertEqual(sql.upper().count('INNER JOIN'), 1)
        self.assertEqual(sql.upper().count('LEFT OUTER JOIN'), 0)

    def test_order_by_fk_pk_field(self):
        """
        Ordering by record__root__id (with __id at the end) should also
        order by the root_id column directly without extra joins.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        sql = str(qs.query)

        # Should order by root_id ASC
        self.assertIn('ASC', sql.upper())
        # Should only have the one join from filter, no extra join
        self.assertEqual(sql.upper().count('INNER JOIN'), 1)
        self.assertEqual(sql.upper().count('LEFT OUTER JOIN'), 0)
