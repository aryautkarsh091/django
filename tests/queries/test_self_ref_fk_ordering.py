"""
Tests for self-referencing foreign key ordering bug.
Ticket: https://code.djangoproject.com/ticket/XXXXX
"""
from django.db import models
from django.test import TestCase


class OneModel(models.Model):
    class Meta:
        ordering = ("-id",)

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("self", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class TwoModel(models.Model):
    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class ThirdModel(models.Model):
    """Test model for non-self-referencing FK with default ordering."""
    class Meta:
        ordering = ("-id",)

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)


class FourthModel(models.Model):
    """Model with FK to ThirdModel to test non-self-referencing case."""
    id = models.BigAutoField(primary_key=True)
    related = models.ForeignKey(ThirdModel, on_delete=models.CASCADE)
    value = models.IntegerField(null=True)


class SelfReferringFKOrderingTests(TestCase):
    """
    Tests for the bug where ordering by a self-referencing foreign key's _id
    field causes incorrect SQL generation with unnecessary JOINs and wrong
    ordering direction.
    """

    @classmethod
    def setUpTestData(cls):
        # Create some test data
        root1 = OneModel.objects.create(id=1, root=None, oneval=1)
        root2 = OneModel.objects.create(id=2, root=None, oneval=2)
        child1 = OneModel.objects.create(id=3, root=root1, oneval=1)
        child2 = OneModel.objects.create(id=4, root=root2, oneval=2)

        TwoModel.objects.create(id=1, record=child1, twoval=10)
        TwoModel.objects.create(id=2, record=child2, twoval=20)

    def test_order_by_self_ref_fk_id_field(self):
        """
        Test that ordering by a self-referencing FK's _id field works correctly.

        The bug manifests as:
        1. Incorrect SQL with unnecessary LEFT OUTER JOIN
        2. Wrong ordering direction (DESC instead of ASC)
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2])
        qs = qs.order_by("record__root_id")

        # Get the SQL query
        query_sql = str(qs.query)

        # The SQL should:
        # 1. NOT have a second join (LEFT OUTER JOIN to T3)
        # 2. Order by record.root_id ASC (not DESC)

        # Check that we don't have T3 alias (unnecessary second join)
        self.assertNotIn('T3', query_sql,
                        "Query should not create unnecessary T3 alias/join")

        # Check the ordering is ASC not DESC
        self.assertIn('ORDER BY', query_sql)
        # The ordering should be on the root_id column in ascending order
        self.assertTrue(
            'root_id" ASC' in query_sql or 'root_id ASC' in query_sql,
            f"Query should order by root_id ASC, got: {query_sql}"
        )

        # Execute the query to make sure it works
        results = list(qs.values_list('id', 'record__root_id'))
        # Should be ordered by root_id ascending
        self.assertEqual(results[0], (1, 1))  # record with root_id=1
        self.assertEqual(results[1], (2, 2))  # record with root_id=2

    def test_order_by_self_ref_fk_id_field_descending(self):
        """
        Test that ordering by a self-referencing FK's _id field with
        descending order works correctly.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2])
        qs = qs.order_by("-record__root_id")

        query_sql = str(qs.query)

        # Check that we don't have T3 alias (unnecessary second join)
        self.assertNotIn('T3', query_sql,
                        "Query should not create unnecessary T3 alias/join")

        # The ordering should be DESC
        self.assertTrue(
            'root_id" DESC' in query_sql or 'root_id DESC' in query_sql,
            f"Query should order by root_id DESC, got: {query_sql}"
        )

        # Execute the query
        results = list(qs.values_list('id', 'record__root_id'))
        # Should be ordered by root_id descending
        self.assertEqual(results[0], (2, 2))  # record with root_id=2
        self.assertEqual(results[1], (1, 1))  # record with root_id=1

    def test_order_by_self_ref_fk_full_path(self):
        """
        Test that ordering by the full path (record__root__id) works correctly.
        This is a workaround that should already work.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2])
        qs = qs.order_by("record__root__id")

        query_sql = str(qs.query)

        # This workaround should work and only use a single INNER JOIN
        # No T3 alias should be present
        join_count = query_sql.count('JOIN')
        self.assertEqual(join_count, 1,
                        f"Query should have only 1 JOIN, got {join_count}")

        # The ordering should be ASC on root_id
        self.assertTrue(
            'root_id" ASC' in query_sql or 'root_id ASC' in query_sql,
            f"Query should order by root_id ASC"
        )

    def test_order_by_non_self_ref_fk_id_field(self):
        """
        Test that the fix also works for non-self-referencing FKs.
        Ensure we didn't break regular FK ordering.
        """
        # Create test data
        third1 = ThirdModel.objects.create(id=10, name="First")
        third2 = ThirdModel.objects.create(id=20, name="Second")
        FourthModel.objects.create(id=1, related=third1, value=100)
        FourthModel.objects.create(id=2, related=third2, value=200)

        qs = FourthModel.objects.order_by("related_id")
        query_sql = str(qs.query)

        # Should order by related_id ASC without unnecessary joins
        # Since ThirdModel has default ordering, but we're using _id field,
        # it should NOT apply that ordering
        self.assertIn('related_id', query_sql.lower())

        # Execute the query
        results = list(qs.values_list('id', 'related_id'))
        self.assertEqual(results[0], (1, 10))  # First by related_id
        self.assertEqual(results[1], (2, 20))  # Second by related_id
