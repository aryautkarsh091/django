"""
Regression tests for #30463 - ordering crash with expressions in Meta.ordering
during multi-table inheritance.
"""
from django.db import models
from django.db.models import F
from django.db.models.expressions import OrderBy
from django.test import SimpleTestCase, TestCase


class ExpressionOrderingInInheritanceTests(TestCase):
    """
    Test that expressions in Meta.ordering work correctly with multi-table
    inheritance, particularly when the parent model has expressions in its
    Meta.ordering and a child model queries inherit that ordering.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Define models dynamically to test the specific scenario
        class ParentModelWithExpressionOrdering(models.Model):
            name = models.CharField(max_length=100)

            class Meta:
                app_label = 'ordering'
                ordering = [OrderBy(F('name').desc())]

        class ChildModelInheritsExpressionOrdering(ParentModelWithExpressionOrdering):
            description = models.CharField(max_length=200)

            class Meta:
                app_label = 'ordering'

        cls.ParentModel = ParentModelWithExpressionOrdering
        cls.ChildModel = ChildModelInheritsExpressionOrdering

    def test_child_model_query_with_parent_expression_ordering(self):
        """
        Test that a child model can be queried when the parent model has
        expressions in Meta.ordering. This used to crash with:
        TypeError: 'OrderBy' object is not subscriptable
        """
        # This should not crash
        queryset = self.ChildModel.objects.all()
        # Get the SQL to trigger compilation
        str(queryset.query)

    def test_child_model_query_with_f_expression_in_parent_ordering(self):
        """
        Test that a child model can be queried when the parent model has
        F expressions in Meta.ordering.
        """
        class ParentWithFOrdering(models.Model):
            value = models.IntegerField()

            class Meta:
                app_label = 'ordering'
                ordering = [F('value').desc()]

        class ChildWithFOrdering(ParentWithFOrdering):
            extra = models.CharField(max_length=50)

            class Meta:
                app_label = 'ordering'

        # This should not crash
        queryset = ChildWithFOrdering.objects.all()
        str(queryset.query)


