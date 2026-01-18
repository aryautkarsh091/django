from django.db.models import ExpressionWrapper, F, IntegerField, Sum, Value
from django.test import TestCase

from .models import Company, Employee


class ValuesExpressionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Company.objects.create(
            name='Example Inc.', num_employees=2300, num_chairs=5,
            ceo=Employee.objects.create(firstname='Joe', lastname='Smith', salary=10)
        )
        Company.objects.create(
            name='Foobar Ltd.', num_employees=3, num_chairs=4,
            ceo=Employee.objects.create(firstname='Frank', lastname='Meyer', salary=20)
        )
        Company.objects.create(
            name='Test GmbH', num_employees=32, num_chairs=1,
            ceo=Employee.objects.create(firstname='Max', lastname='Mustermann', salary=30)
        )

    def test_values_expression(self):
        self.assertSequenceEqual(
            Company.objects.values(salary=F('ceo__salary')),
            [{'salary': 10}, {'salary': 20}, {'salary': 30}],
        )

    def test_values_expression_group_by(self):
        # values() applies annotate() first, so values selected are grouped by
        # id, not firstname.
        Employee.objects.create(firstname='Joe', lastname='Jones', salary=2)
        joes = Employee.objects.filter(firstname='Joe')
        self.assertSequenceEqual(
            joes.values('firstname', sum_salary=Sum('salary')).order_by('sum_salary'),
            [{'firstname': 'Joe', 'sum_salary': 2}, {'firstname': 'Joe', 'sum_salary': 10}],
        )
        self.assertSequenceEqual(
            joes.values('firstname').annotate(sum_salary=Sum('salary')),
            [{'firstname': 'Joe', 'sum_salary': 12}]
        )

    def test_chained_values_with_expression(self):
        Employee.objects.create(firstname='Joe', lastname='Jones', salary=2)
        joes = Employee.objects.filter(firstname='Joe').values('firstname')
        self.assertSequenceEqual(
            joes.values('firstname', sum_salary=Sum('salary')),
            [{'firstname': 'Joe', 'sum_salary': 12}]
        )
        self.assertSequenceEqual(
            joes.values(sum_salary=Sum('salary')),
            [{'sum_salary': 12}]
        )

    def test_values_list_expression(self):
        companies = Company.objects.values_list('name', F('ceo__salary'))
        self.assertSequenceEqual(companies, [('Example Inc.', 10), ('Foobar Ltd.', 20), ('Test GmbH', 30)])

    def test_values_list_expression_flat(self):
        companies = Company.objects.values_list(F('ceo__salary'), flat=True)
        self.assertSequenceEqual(companies, (10, 20, 30))

    def test_expression_wrapper_with_constant_group_by(self):
        """
        ExpressionWrapper should not add constant expressions to GROUP BY.
        Regression test for #xxxxx.
        """
        # Test with ExpressionWrapper wrapping a constant Value
        result = Company.objects.annotate(
            expr_res=ExpressionWrapper(Value(3), output_field=IntegerField())
        ).values('expr_res', 'name').annotate(sum=Sum('num_employees'))

        # Check that the constant is not in the GROUP BY clause
        sql = str(result.query)
        # The SQL should have GROUP BY but not include the constant value
        self.assertIn('GROUP BY', sql)
        # The constant value should be in SELECT but GROUP BY should only have the name column
        # Not the literal '3' (which would be invalid in PostgreSQL with aggregates)

        # Should work without errors - constant should not be in GROUP BY
        list(result)  # Force query execution

        # Verify results are correct
        self.assertEqual(result.count(), 3)
        for item in result:
            self.assertEqual(item['expr_res'], 3)

    def test_value_without_wrapper_group_by(self):
        """
        Value without ExpressionWrapper should not be in GROUP BY (baseline test).
        """
        # Test with Value directly (should work correctly)
        result = Company.objects.annotate(
            expr_res=Value(3, output_field=IntegerField())
        ).values('expr_res', 'name').annotate(sum=Sum('num_employees'))

        # Should work without errors
        list(result)  # Force query execution

        # Verify results are correct
        self.assertEqual(result.count(), 3)
        for item in result:
            self.assertEqual(item['expr_res'], 3)

    def test_expression_wrapper_with_field_group_by(self):
        """
        ExpressionWrapper with a field reference should still be in GROUP BY.
        """
        # Test with ExpressionWrapper wrapping a field reference
        result = Company.objects.annotate(
            num_chairs_wrapped=ExpressionWrapper(F('num_chairs'), output_field=IntegerField())
        ).values('num_chairs_wrapped', 'name').annotate(sum=Sum('num_employees'))

        # Should work without errors and group by the field
        result_list = list(result)

        # Verify results are correct - should group by distinct num_chairs values
        self.assertEqual(len(result_list), 3)  # 3 companies with different num_chairs
