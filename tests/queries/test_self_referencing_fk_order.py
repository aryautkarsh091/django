"""
Tests for ordering by self-referencing foreign key _id fields.
Regression test for bug where ordering by a self-referencing FK's _id field
causes unnecessary joins and incorrect sort direction.
"""
from django.db import connection, models
from django.test import TestCase
from django.test.utils import isolate_apps


@isolate_apps('queries')
class SelfReferencingFKOrderingTests(TestCase):
    """
    Test ordering by self-referencing foreign key _id fields.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Create models on the fly for isolation
        class OneModel(models.Model):
            class Meta:
                app_label = 'queries'
                ordering = ("-id",)

            id = models.BigAutoField(primary_key=True)
            root = models.ForeignKey(
                "OneModel",
                on_delete=models.CASCADE,
                null=True
            )
            oneval = models.BigIntegerField(null=True)

        class TwoModel(models.Model):
            class Meta:
                app_label = 'queries'

            id = models.BigAutoField(primary_key=True)
            record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
            twoval = models.BigIntegerField(null=True)

        cls.OneModel = OneModel
        cls.TwoModel = TwoModel

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Test that ordering by a self-referencing FK's _id field doesn't create
        unnecessary joins and uses the correct sort direction.
        """
        qs = self.TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        sql = str(qs.query)

        # Should order by ASC (not DESC from OneModel's Meta ordering)
        self.assertIn('ORDER BY', sql.upper())
        # The ordering should be ascending (ASC or implicit)
        # Should NOT have "DESC" at the end of the query
        order_clause = sql[sql.upper().rfind('ORDER BY'):]
        self.assertNotIn(' DESC', order_clause)

        # Should only have ONE join (from TwoModel to OneModel for the filter)
        # Not TWO joins (second join would be OneModel to itself)
        join_count = sql.upper().count('JOIN')
        self.assertEqual(
            join_count,
            1,
            f"Expected 1 JOIN but found {join_count}. SQL: {sql}"
        )

        # Should NOT create a LEFT OUTER JOIN to T3
        self.assertNotIn('T3', sql)

    def test_order_by_self_referencing_fk_id_field_descending(self):
        """
        Test that explicit descending order is respected for self-referencing FK _id fields.
        """
        qs = self.TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        sql = str(qs.query)

        # Should order by DESC
        self.assertIn('ORDER BY', sql.upper())
        order_clause = sql[sql.upper().rfind('ORDER BY'):]
        self.assertIn(' DESC', order_clause)

        # Should still only have ONE join
        join_count = sql.upper().count('JOIN')
        self.assertEqual(
            join_count,
            1,
            f"Expected 1 JOIN but found {join_count}. SQL: {sql}"
        )

        # Should NOT create a LEFT OUTER JOIN to T3
        self.assertNotIn('T3', sql)

    def test_order_by_self_referencing_fk_vs_fk_id(self):
        """
        Test that ordering by 'record__root' (relation) applies related model's
        ordering, while 'record__root_id' (field) orders directly by the column.
        """
        qs1 = self.TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs1 = qs1.order_by("record__root_id")

        qs2 = self.TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs2 = qs2.order_by("record__root")

        sql1 = str(qs1.query)
        sql2 = str(qs2.query)

        # root_id (field) should have 1 join, root (relation) has 2 joins
        # because it follows the relation to apply OneModel's default ordering
        join_count1 = sql1.upper().count('JOIN')
        join_count2 = sql2.upper().count('JOIN')

        self.assertEqual(join_count1, 1, f"Expected 1 join for 'root_id', got {join_count1}")
        self.assertEqual(join_count2, 2, f"Expected 2 joins for 'root', got {join_count2}")
