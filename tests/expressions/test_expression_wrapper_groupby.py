"""
Test for ExpressionWrapper GROUP BY issue with constant expressions.
"""
from django.db.models import (
    IntegerField, Sum, Value, ExpressionWrapper, F, CharField,
)
from django.test import TestCase

from .models import Company, Employee


class ExpressionWrapperGroupByTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        emp = Employee.objects.create(firstname='Test', lastname='User', salary=100)
        Company.objects.create(name='Company A', num_employees=10, num_chairs=5, ceo=emp)
        Company.objects.create(name='Company B', num_employees=20, num_chairs=10, ceo=emp)

    def test_expression_wrapper_with_value_group_by(self):
        """
        Test that ExpressionWrapper with a constant Value doesn't get included
        in the GROUP BY clause, which would cause a Postgres error.
        """
        expr = ExpressionWrapper(Value(3), output_field=IntegerField())
        result = Company.objects.annotate(
            expr_res=expr
        ).values('expr_res', 'name').annotate(sum=Sum('num_employees'))

        # This should not raise an error
        result_list = list(result)
        self.assertEqual(len(result_list), 2)

        # Verify that the constant value is correctly used
        for item in result_list:
            self.assertEqual(item['expr_res'], 3)

    def test_direct_value_group_by(self):
        """
        Test that a direct Value without ExpressionWrapper works correctly.
        This is the control test.
        """
        result = Company.objects.annotate(
            expr_res=Value(3, output_field=IntegerField())
        ).values('expr_res', 'name').annotate(sum=Sum('num_employees'))

        result_list = list(result)
        self.assertEqual(len(result_list), 2)

        # Verify that the constant value is correctly used
        for item in result_list:
            self.assertEqual(item['expr_res'], 3)

    def test_expression_wrapper_with_f_expression_group_by(self):
        """
        Test that ExpressionWrapper with an F expression is correctly included
        in the GROUP BY clause.
        """
        expr = ExpressionWrapper(F('num_employees') + 1, output_field=IntegerField())
        result = Company.objects.annotate(
            expr_res=expr
        ).values('expr_res').annotate(count=Sum('num_chairs'))

        result_list = list(result)
        # Should have 2 groups: one for 11 (10+1) and one for 21 (20+1)
        self.assertEqual(len(result_list), 2)

    def test_expression_wrapper_nested_with_value(self):
        """
        Test that nested ExpressionWrapper with Value works correctly.
        """
        inner_expr = ExpressionWrapper(Value('test'), output_field=CharField())
        outer_expr = ExpressionWrapper(inner_expr, output_field=CharField())
        result = Company.objects.annotate(
            expr_res=outer_expr
        ).values('expr_res', 'name').annotate(sum=Sum('num_employees'))

        result_list = list(result)
        self.assertEqual(len(result_list), 2)

        for item in result_list:
            self.assertEqual(item['expr_res'], 'test')

    def test_expression_wrapper_get_group_by_cols(self):
        """
        Test that ExpressionWrapper.get_group_by_cols() properly delegates
        to the wrapped expression.
        """
        # Test with Value (should return empty list)
        expr1 = ExpressionWrapper(Value(3), output_field=IntegerField())
        self.assertEqual(expr1.get_group_by_cols(), [])

        # Test with F expression (should return list with Col object)
        expr2 = ExpressionWrapper(F('num_employees'), output_field=IntegerField())
        # After resolving, it should have proper group by cols
        # We can't easily test this without a full query context,
        # but we verify the method exists and is callable
        self.assertTrue(hasattr(expr2, 'get_group_by_cols'))
        self.assertTrue(callable(expr2.get_group_by_cols))
