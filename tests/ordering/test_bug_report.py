"""
Test for the exact bug report scenario.
Reproduces the issue from the Django ticket about self-referencing foreign keys.
"""
from django.db import models
from django.test import TestCase


class OneModel(models.Model):
    """Model with self-referencing FK and default ordering (from bug report)."""
    class Meta:
        ordering = ("-id",)
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("self", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class TwoModel(models.Model):
    """Model referencing OneModel (from bug report)."""
    class Meta:
        app_label = 'ordering'

    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class BugReportTests(TestCase):
    """
    Test the exact scenario from the bug report.

    Initially discovered on 2.2.10 but verified still happens on 3.0.6.
    The bug was that order_by("record__root_id") would:
    1. Create an unnecessary LEFT OUTER JOIN
    2. Order by DESC instead of ASC (due to model's Meta.ordering)
    """

    @classmethod
    def setUpTestData(cls):
        # Create test data
        cls.root1 = OneModel.objects.create(id=1, oneval=1)
        cls.root2 = OneModel.objects.create(id=2, oneval=2)
        cls.root3 = OneModel.objects.create(id=3, oneval=3)

        cls.child1 = OneModel.objects.create(id=10, root=cls.root3, oneval=1)
        cls.child2 = OneModel.objects.create(id=11, root=cls.root1, oneval=2)
        cls.child3 = OneModel.objects.create(id=12, root=cls.root2, oneval=3)

        cls.two1 = TwoModel.objects.create(record=cls.child1, twoval=100)
        cls.two2 = TwoModel.objects.create(record=cls.child2, twoval=200)
        cls.two3 = TwoModel.objects.create(record=cls.child3, twoval=300)

    def test_bug_report_scenario_order_by_root_id(self):
        """
        Test the exact problematic query from the bug report.

        The bug report showed:
        qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
        qs = qs.order_by("record__root_id")

        Expected: ORDER BY "orion_onemodel"."root_id" ASC
        Bug produced: ORDER BY T3."id" DESC (with LEFT OUTER JOIN)
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        sql = str(qs.query)

        # Should NOT have unnecessary T3 alias
        self.assertNotIn('T3', sql)

        # Should order by root_id ASC, not DESC
        self.assertIn('ASC', sql)
        self.assertNotIn('DESC', sql)

        # Should only have one INNER JOIN
        self.assertEqual(sql.count('INNER JOIN'), 1)
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 0)

        # Verify actual results
        results = list(qs.values_list('record__root_id', flat=True))
        self.assertEqual(results, [1, 2, 3])

    def test_bug_report_scenario_inverted_order(self):
        """
        Test with inverted sort order.

        The bug report showed that -record__root_id produced ASC (opposite).
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        sql = str(qs.query)

        # Should order by DESC
        self.assertIn('DESC', sql)

        # Verify actual results
        results = list(qs.values_list('record__root_id', flat=True))
        self.assertEqual(results, [3, 2, 1])

    def test_bug_report_workaround_double_underscore_id(self):
        """
        Test the workaround mentioned in the bug report.

        order_by("record__root__id") was noted to work correctly.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        sql = str(qs.query)

        # This should produce optimal SQL
        self.assertEqual(sql.count('INNER JOIN'), 1)
        self.assertEqual(sql.count('LEFT OUTER JOIN'), 0)
        self.assertIn('ASC', sql)

        # Verify actual results
        results = list(qs.values_list('record__root_id', flat=True))
        self.assertEqual(results, [1, 2, 3])
