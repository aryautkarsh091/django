"""
Test case for expression ordering with multi-table inheritance.
This tests the fix for the bug where Meta.ordering with expressions crashes
when querying a child model with multi-table inheritance.
"""
from django.db import models
from django.db.models import F
from django.db.models.expressions import OrderBy
from django.test import TestCase


# Test models for this specific test
class ParentWithExpressionOrdering(models.Model):
    """Parent model with ordering using OrderBy expression"""
    name = models.CharField(max_length=100)

    class Meta:
        # Using an expression in ordering
        ordering = [F('name').desc()]


class ChildOfExpressionParent(ParentWithExpressionOrdering):
    """Child model using multi-table inheritance from parent with expression ordering"""
    age = models.IntegerField()


class RelatedToExpressionParent(models.Model):
    """Model with FK to parent that has expression ordering"""
    parent = models.ForeignKey(ParentWithExpressionOrdering, on_delete=models.CASCADE)
    description = models.CharField(max_length=100)


class ExpressionOrderingInheritanceTests(TestCase):
    """
    Tests for expression-based ordering in Meta.ordering with multi-table inheritance.

    This addresses the bug where get_order_dir() is called with an OrderBy object
    instead of a string when processing ordering in find_ordering_name().
    """

    def test_child_query_with_parent_expression_ordering(self):
        """
        Test that querying a child model works when parent has expression ordering.

        This is the primary bug scenario: when Child inherits from Parent and Parent
        has Meta.ordering with expressions, querying Child.objects.all() should not crash.
        """
        # Should not raise an error
        queryset = ChildOfExpressionParent.objects.all()
        sql, params = queryset.query.get_compiler('default').as_sql()

        # Verify SQL contains ORDER BY
        self.assertIn('ORDER BY', sql.upper())

    def test_child_query_execution_with_parent_expression_ordering(self):
        """Test that we can actually execute queries on child with expression ordering."""
        # Create test data
        child1 = ChildOfExpressionParent.objects.create(name='Alice', age=10)
        child2 = ChildOfExpressionParent.objects.create(name='Bob', age=20)
        child3 = ChildOfExpressionParent.objects.create(name='Charlie', age=15)

        # Should execute successfully and return results in descending name order
        children = list(ChildOfExpressionParent.objects.all())
        self.assertEqual(len(children), 3)

        # Verify ordering (descending by name)
        names = [c.name for c in children]
        self.assertEqual(names, ['Charlie', 'Bob', 'Alice'])

    def test_related_query_ordering_with_expression_parent(self):
        """
        Test ordering by a FK field when that FK's model has expression ordering.

        This tests the recursive case in find_ordering_name where it processes
        opts.ordering when traversing a relation.
        """
        parent1 = ParentWithExpressionOrdering.objects.create(name='Z-Parent')
        parent2 = ParentWithExpressionOrdering.objects.create(name='A-Parent')

        rel1 = RelatedToExpressionParent.objects.create(parent=parent1, description='First')
        rel2 = RelatedToExpressionParent.objects.create(parent=parent2, description='Second')

        # Should not crash when ordering by FK to model with expression ordering
        queryset = RelatedToExpressionParent.objects.all().order_by('parent')
        sql, params = queryset.query.get_compiler('default').as_sql()

        # Should execute successfully
        related = list(queryset)
        self.assertEqual(len(related), 2)

    def test_parent_query_still_works(self):
        """Ensure parent model queries still work correctly."""
        parent1 = ParentWithExpressionOrdering.objects.create(name='Alice')
        parent2 = ParentWithExpressionOrdering.objects.create(name='Bob')

        parents = list(ParentWithExpressionOrdering.objects.all())
        self.assertEqual(len(parents), 2)

        # Should be ordered descending by name
        names = [p.name for p in parents]
        self.assertEqual(names, ['Bob', 'Alice'])
