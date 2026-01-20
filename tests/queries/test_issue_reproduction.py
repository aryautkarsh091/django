"""
Direct reproduction of the issue reported in the ticket.
Tests the exact models and queries described in the bug report.
"""
from django.db import models
from django.test import TestCase


class OneModel(models.Model):
    class Meta:
        ordering = ("-id",)
        app_label = 'queries'

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("self", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class TwoModel(models.Model):
    class Meta:
        app_label = 'queries'

    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class IssueReproductionTests(TestCase):
    """
    Test cases that directly reproduce the bug report.
    """

    @classmethod
    def setUpTestData(cls):
        # Create OneModel instances with self-referencing structure
        cls.one1 = OneModel.objects.create(oneval=1, root=None)
        cls.one2 = OneModel.objects.create(oneval=2, root=cls.one1)
        cls.one3 = OneModel.objects.create(oneval=3, root=cls.one1)

        # Create TwoModel instances
        cls.two1 = TwoModel.objects.create(record=cls.one1, twoval=10)
        cls.two2 = TwoModel.objects.create(record=cls.one2, twoval=20)
        cls.two3 = TwoModel.objects.create(record=cls.one3, twoval=30)

    def test_order_by_record_root_id_ascending(self):
        """
        The problematic query from the issue:
        qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
        qs = qs.order_by("record__root_id")

        This should:
        1. Have only one INNER JOIN (to OneModel via record)
        2. Order by OneModel.root_id in ASC order (not DESC)
        3. NOT create a LEFT OUTER JOIN to a second OneModel table
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")
        query_str = str(qs.query)

        # Should only have one JOIN
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should only have one JOIN, not two")

        # Should not have LEFT OUTER JOIN
        self.assertNotIn('LEFT OUTER JOIN', query_str,
                        "Should not create a LEFT OUTER JOIN")

        # Should not reference a second alias (like T3)
        # The base table is the first, record join is second, so T3 would be third
        self.assertNotIn(' T3 ', query_str,
                        "Should not create a third table alias")

        # The ORDER BY should be ASC, not DESC
        # (DESC would come from OneModel's default ordering being incorrectly applied)
        order_by_clause = query_str.split('ORDER BY')[-1]

        # Should order by root_id in ASC order
        # Verify the actual ordering of results
        results = list(qs)
        root_ids = [r.record.root_id for r in results]
        # None values sort first in PostgreSQL and last in MySQL, but should be in ASC order
        root_ids_not_none = [rid for rid in root_ids if rid is not None]
        self.assertEqual(root_ids_not_none, sorted(root_ids_not_none),
                        "Should be ordered by root_id in ascending order")

    def test_order_by_record_root_id_descending(self):
        """
        The inverted query from the issue:
        qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
        qs = qs.order_by("-record__root_id")

        Should order by root_id DESC, not ASC (which would happen if the default
        ordering was being inverted).
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")
        query_str = str(qs.query)

        # Should only have one JOIN
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should only have one JOIN for descending order")

        # Should not have LEFT OUTER JOIN
        self.assertNotIn('LEFT OUTER JOIN', query_str,
                        "Should not create a LEFT OUTER JOIN for descending order")

        # Verify the actual ordering of results
        results = list(qs)
        root_ids = [r.record.root_id for r in results]
        root_ids_not_none = [rid for rid in root_ids if rid is not None]
        self.assertEqual(root_ids_not_none, sorted(root_ids_not_none, reverse=True),
                        "Should be ordered by root_id in descending order")

    def test_order_by_record_root_without_id(self):
        """
        When ordering by record__root (without _id), it should apply the
        related model's default ordering. This is the existing behavior.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root")

        # This case may create a second join since we're traversing to the parent
        # and applying its default ordering
        results = list(qs)
        self.assertEqual(len(results), 3)

    def test_order_by_record_root__id_explicit(self):
        """
        The workaround from the issue:
        qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
        qs = qs.order_by("record__root__id")

        This should work correctly by ordering by the parent's id field.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")
        query_str = str(qs.query)

        # Should only have one JOIN (to OneModel)
        # When ordering by root__id where root is a FK, and we're ordering by
        # the id of that FK target, Django can optimize to use root_id column
        self.assertEqual(query_str.count('JOIN'), 1,
                        "Should only have one JOIN when ordering by record__root__id")

        # Verify ordering
        results = list(qs)
        root_ids = [r.record.root_id for r in results]
        root_ids_not_none = [rid for rid in root_ids if rid is not None]
        self.assertEqual(root_ids_not_none, sorted(root_ids_not_none))
