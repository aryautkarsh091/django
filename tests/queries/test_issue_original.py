"""
Test for the original issue reported with self-referencing foreign key ordering.
This reproduces the exact scenario from the bug report.
"""
from django.db import models
from django.test import TestCase


class OneModel(models.Model):
    class Meta:
        ordering = ("-id",)
        app_label = 'queries'

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("OneModel", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class TwoModel(models.Model):
    class Meta:
        app_label = 'queries'

    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class OriginalIssueTests(TestCase):
    """
    Tests for the original bug report showing incorrect SQL generation
    when ordering by self-referencing foreign key _id field.
    """

    @classmethod
    def setUpTestData(cls):
        # Create OneModel instances with self-referencing root field
        cls.one1 = OneModel.objects.create(oneval=1)
        cls.one2 = OneModel.objects.create(root=cls.one1, oneval=2)
        cls.one3 = OneModel.objects.create(root=cls.one1, oneval=3)

        # Create TwoModel instances
        cls.two1 = TwoModel.objects.create(record=cls.one2, twoval=10)
        cls.two2 = TwoModel.objects.create(record=cls.one3, twoval=20)
        cls.two3 = TwoModel.objects.create(record=cls.one1, twoval=30)

    def test_order_by_record_root_id_original_issue(self):
        """
        Test the original problematic query: order_by("record__root_id")

        Before the fix, this would:
        1. Create an unnecessary LEFT OUTER JOIN to a second OneModel table
        2. Order by T3."id" DESC (applying OneModel's default ordering)

        After the fix, this should:
        1. Use only the INNER JOIN to the OneModel table
        2. Order by "queries_onemodel"."root_id" ASC
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")
        sql = str(qs.query)

        # Should only have one JOIN (INNER JOIN to OneModel table)
        join_count = sql.upper().count('JOIN')
        self.assertEqual(join_count, 1,
            f"Expected 1 JOIN but found {join_count}. SQL: {sql}")

        # Should not have LEFT OUTER JOIN
        self.assertNotIn('LEFT OUTER JOIN', sql.upper(),
            f"Should not have LEFT OUTER JOIN. SQL: {sql}")

        # Should order by ASC (not DESC from model's default ordering)
        # The exact column name may vary, but should be ASC
        self.assertIn('ASC', sql.upper(),
            f"Should order by ASC. SQL: {sql}")

        # Execute to ensure it works
        results = list(qs)
        self.assertEqual(len(results), 3)

    def test_order_by_record_root_id_descending(self):
        """
        Test with explicit descending order: order_by("-record__root_id")

        Before the fix, this would incorrectly show ASC due to inverting
        the model's default DESC ordering.

        After the fix, this should correctly show DESC.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")
        sql = str(qs.query)

        # Should only have one JOIN
        join_count = sql.upper().count('JOIN')
        self.assertEqual(join_count, 1,
            f"Expected 1 JOIN but found {join_count}. SQL: {sql}")

        # Should order by DESC
        self.assertIn('DESC', sql.upper(),
            f"Should order by DESC. SQL: {sql}")

        # Execute to ensure it works
        results = list(qs)
        self.assertEqual(len(results), 3)

    def test_order_by_record_root_no_suffix(self):
        """
        Test ordering by the relation itself: order_by("record__root")

        This is different from ordering by "record__root_id" - when ordering
        by the relation object itself, it's expected to use the related
        model's default ordering.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root")
        sql = str(qs.query)

        # This case may have a LEFT OUTER JOIN since we're following
        # the relation to use its default ordering
        # Just verify the query executes
        results = list(qs)
        self.assertEqual(len(results), 3)

    def test_order_by_record_root_pk(self):
        """
        Test the working case from the bug report: order_by("record__root__id")

        This always worked correctly because it explicitly references the
        related object's id field.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")
        sql = str(qs.query)

        # Should not have unnecessary joins
        self.assertIn('ORDER BY', sql.upper())

        # Execute to ensure it works
        results = list(qs)
        self.assertEqual(len(results), 3)

    def test_comparison_between_root_id_and_root_pk(self):
        """
        Verify that order_by("record__root_id") and
        order_by("record__root__id") produce the same results.

        These should be equivalent since they both order by the foreign key column.
        """
        qs1 = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs1 = qs1.order_by("record__root_id")

        qs2 = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs2 = qs2.order_by("record__root__id")

        results1 = list(qs1.values_list('id', flat=True))
        results2 = list(qs2.values_list('id', flat=True))

        self.assertEqual(results1, results2)
