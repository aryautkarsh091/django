"""
Test for self-referencing foreign key ordering bug.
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


class ThirdModel(models.Model):
    """Model with default ordering to test non-self-referencing FK"""
    class Meta:
        ordering = ("-id",)
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100, null=True)


class FourthModel(models.Model):
    """Model that references ThirdModel"""
    class Meta:
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    third = models.ForeignKey(ThirdModel, on_delete=models.CASCADE)
    value = models.BigIntegerField(null=True)


class SelfReferencingFKOrderingTests(TestCase):
    """
    Test that ordering by a self-referencing foreign key's _id field works correctly.
    """

    @classmethod
    def setUpTestData(cls):
        # Create root records
        cls.root1 = OneModel.objects.create(id=1, root=None, oneval=1)
        cls.root2 = OneModel.objects.create(id=2, root=None, oneval=2)
        cls.root3 = OneModel.objects.create(id=3, root=None, oneval=3)

        # Create child records
        cls.child1 = OneModel.objects.create(id=11, root=cls.root1, oneval=1)
        cls.child2 = OneModel.objects.create(id=12, root=cls.root2, oneval=2)
        cls.child3 = OneModel.objects.create(id=13, root=cls.root3, oneval=3)

        # Create TwoModel records
        cls.two1 = TwoModel.objects.create(record=cls.child1, twoval=1)
        cls.two2 = TwoModel.objects.create(record=cls.child2, twoval=2)
        cls.two3 = TwoModel.objects.create(record=cls.child3, twoval=3)

        # Create ThirdModel and FourthModel records
        cls.third1 = ThirdModel.objects.create(id=1, name="First")
        cls.third2 = ThirdModel.objects.create(id=2, name="Second")
        cls.third3 = ThirdModel.objects.create(id=3, name="Third")

        cls.fourth1 = FourthModel.objects.create(third=cls.third1, value=1)
        cls.fourth2 = FourthModel.objects.create(third=cls.third2, value=2)
        cls.fourth3 = FourthModel.objects.create(third=cls.third3, value=3)

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Test ordering by record__root_id should:
        1. Use ASC order (not DESC from model's default ordering)
        2. Not create an unnecessary join
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        # Check the SQL
        sql = str(qs.query)

        # Should order by ASC, not DESC
        self.assertIn('ASC', sql)
        self.assertNotIn('ORDER BY T3."id" DESC', sql)

        # Should not have an unnecessary LEFT OUTER JOIN
        # The query should use the record's root_id directly, not join to root table
        self.assertNotIn('LEFT OUTER JOIN', sql)

        # Should order by the root_id column directly
        self.assertIn('"ordering_onemodel"."root_id"', sql)

        # Verify the actual ordering works correctly
        results = list(qs)
        self.assertEqual(results[0].id, self.two1.id)
        self.assertEqual(results[1].id, self.two2.id)
        self.assertEqual(results[2].id, self.two3.id)

    def test_order_by_self_referencing_fk_id_field_desc(self):
        """
        Test ordering by -record__root_id should use DESC order.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        # Check the SQL
        sql = str(qs.query)

        # Should order by DESC
        self.assertIn('DESC', sql)

        # Should not have an unnecessary LEFT OUTER JOIN
        self.assertNotIn('LEFT OUTER JOIN', sql)

        # Verify the actual ordering works correctly
        results = list(qs)
        self.assertEqual(results[0].id, self.two3.id)
        self.assertEqual(results[1].id, self.two2.id)
        self.assertEqual(results[2].id, self.two1.id)

    def test_order_by_self_referencing_fk_full_path(self):
        """
        Test ordering by record__root__id should work correctly (accessing the actual field).
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        # Check the SQL
        sql = str(qs.query)

        # Should order by ASC
        self.assertIn('ASC', sql)

        # This version should be optimized to use root_id directly
        self.assertIn('"ordering_onemodel"."root_id"', sql)

        # Verify the actual ordering works correctly
        results = list(qs)
        self.assertEqual(results[0].id, self.two1.id)
        self.assertEqual(results[1].id, self.two2.id)
        self.assertEqual(results[2].id, self.two3.id)

    def test_order_by_relation_vs_relation_id(self):
        """
        Test that ordering by 'record__root' applies model's default ordering,
        while 'record__root_id' does not.
        """
        qs_by_root = TwoModel.objects.filter(record__oneval__in=[1, 2, 3]).order_by("record__root")
        qs_by_root_id = TwoModel.objects.filter(record__oneval__in=[1, 2, 3]).order_by("record__root_id")

        sql_by_root = str(qs_by_root.query)
        sql_by_root_id = str(qs_by_root_id.query)

        # When ordering by 'record__root', should join to the root table and apply default ordering
        self.assertIn('LEFT OUTER JOIN', sql_by_root)
        # Default ordering of OneModel is '-id', so it should be DESC
        self.assertIn('DESC', sql_by_root)

        # When ordering by 'record__root_id', should NOT join and should be ASC
        self.assertNotIn('LEFT OUTER JOIN', sql_by_root_id)
        self.assertIn('ASC', sql_by_root_id)
        self.assertIn('"ordering_onemodel"."root_id"', sql_by_root_id)

    def test_order_by_regular_fk_id_field(self):
        """
        Test that ordering by a regular (non-self-referencing) FK's _id field
        also works correctly and doesn't apply the related model's default ordering.
        """
        qs = FourthModel.objects.filter(value__in=[1, 2, 3])
        qs = qs.order_by("third_id")

        sql = str(qs.query)

        # Should order by ASC, not DESC from ThirdModel's default ordering
        self.assertIn('ASC', sql)
        self.assertNotIn('DESC', sql)

        # Should not have an unnecessary join
        self.assertNotIn('LEFT OUTER JOIN', sql)
        self.assertNotIn('INNER JOIN "ordering_thirdmodel"', sql)

        # Should order by the third_id column directly
        self.assertIn('"ordering_fourthmodel"."third_id"', sql)

        # Verify the actual ordering works correctly
        results = list(qs)
        self.assertEqual(results[0].id, self.fourth1.id)
        self.assertEqual(results[1].id, self.fourth2.id)
        self.assertEqual(results[2].id, self.fourth3.id)
