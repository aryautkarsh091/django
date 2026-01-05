"""
Tests for self-referencing foreign key ordering with _id fields.
Regression test for issue where ordering by a self-referencing FK's _id field
causes incorrect SQL with extra joins and wrong sort order.
"""
from django.db import models
from django.test import TestCase


class OneModel(models.Model):
    """Model with self-referencing foreign key and default ordering."""
    class Meta:
        ordering = ("-id",)

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("OneModel", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)


class TwoModel(models.Model):
    """Model with FK to OneModel."""
    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)


class SelfReferencingFKOrderingTests(TestCase):
    """Tests for ordering by _id field of self-referencing foreign key."""

    @classmethod
    def setUpTestData(cls):
        # Create some test data
        root1 = OneModel.objects.create(oneval=1, root=None)
        root2 = OneModel.objects.create(oneval=2, root=None)
        root3 = OneModel.objects.create(oneval=3, root=None)

        child1 = OneModel.objects.create(oneval=1, root=root1)
        child2 = OneModel.objects.create(oneval=2, root=root2)
        child3 = OneModel.objects.create(oneval=3, root=root3)

        TwoModel.objects.create(record=child1, twoval=10)
        TwoModel.objects.create(record=child2, twoval=20)
        TwoModel.objects.create(record=child3, twoval=30)

    def test_order_by_self_referencing_fk_id_field(self):
        """
        Test that ordering by a self-referencing FK's _id field (e.g., record__root_id)
        produces correct SQL without extra joins and with correct sort order.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root_id")

        # Get the SQL query
        query_str = str(qs.query)

        # Check that we don't have an extra LEFT OUTER JOIN
        # There should only be one INNER JOIN to OneModel for the filter and ordering
        join_count = query_str.count('JOIN')
        self.assertEqual(join_count, 1,
            f"Expected 1 JOIN but got {join_count}. Query: {query_str}")

        # Check that we don't have a LEFT OUTER JOIN (which would indicate the bug)
        self.assertNotIn('LEFT OUTER JOIN', query_str,
            f"Unexpected LEFT OUTER JOIN in query: {query_str}")

        # Check that the ORDER BY clause uses the correct column with ASC
        self.assertIn('ORDER BY', query_str)
        # The ORDER BY should reference the root_id column directly, not through a join
        self.assertRegex(query_str, r'ORDER BY.*root_id.*ASC',
            f"Expected ORDER BY with ASC direction on root_id. Query: {query_str}")

        # Verify the query executes without errors
        list(qs)

    def test_order_by_self_referencing_fk_id_field_descending(self):
        """
        Test that ordering by a self-referencing FK's _id field with descending order
        produces correct SQL with DESC, not ASC (inverse of the model's default ordering).
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("-record__root_id")

        # Get the SQL query
        query_str = str(qs.query)

        # Check for DESC in ORDER BY
        self.assertIn('ORDER BY', query_str)
        self.assertRegex(query_str, r'ORDER BY.*root_id.*DESC',
            f"Expected ORDER BY with DESC direction on root_id. Query: {query_str}")

        # Verify the query executes without errors
        list(qs)

    def test_order_by_self_referencing_fk_relation(self):
        """
        Test that ordering by the full relation (record__root) correctly applies
        the related model's default ordering.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root")

        # Get the SQL query
        query_str = str(qs.query)

        # When ordering by the full relation, we expect the related model's
        # default ordering to be applied (which is "-id" for OneModel)
        # This requires joining to the related table
        self.assertIn('ORDER BY', query_str)

        # Verify the query executes without errors
        list(qs)

    def test_order_by_self_referencing_fk_pk(self):
        """
        Test that ordering by record__root__id (through the full relation)
        produces correct SQL.
        """
        qs = TwoModel.objects.filter(record__oneval__in=[1, 2, 3])
        qs = qs.order_by("record__root__id")

        # Get the SQL query
        query_str = str(qs.query)

        # Check that we only have one JOIN
        join_count = query_str.count('JOIN')
        self.assertEqual(join_count, 1,
            f"Expected 1 JOIN but got {join_count}. Query: {query_str}")

        # Check that the ORDER BY clause is correct
        self.assertIn('ORDER BY', query_str)
        self.assertRegex(query_str, r'ORDER BY.*root_id.*ASC',
            f"Expected ORDER BY with ASC direction. Query: {query_str}")

        # Verify the query executes without errors
        list(qs)
