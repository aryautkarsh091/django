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

    def test_expression_wrapper_with_constant_value_in_group_by(self):
        """
        ExpressionWrapper wrapping a constant Value should not be included
        in the GROUP BY clause, just like unwrapped Value objects.
        Regression test for #XXXXX.
        """
        # This should work - Value without ExpressionWrapper
        result_unwrapped = Company.objects.annotate(
            expr_res=Value(3, output_field=IntegerField())
        ).values('expr_res', 'name').annotate(sum_employees=Sum('num_employees'))

        # This should also work - Value with ExpressionWrapper
        wrapped_expr = ExpressionWrapper(
            Value(3, output_field=IntegerField()),
            output_field=IntegerField()
        )
        result_wrapped = Company.objects.annotate(
            expr_res=wrapped_expr
        ).values('expr_res', 'name').annotate(sum_employees=Sum('num_employees'))

        # Both should produce the same results
        unwrapped_list = list(result_unwrapped.order_by('name'))
        wrapped_list = list(result_wrapped.order_by('name'))

        self.assertEqual(len(unwrapped_list), 3)
        self.assertEqual(len(wrapped_list), 3)
        self.assertEqual(unwrapped_list, wrapped_list)

        # Verify the constant value is present in results
        for result in wrapped_list:
            self.assertEqual(result['expr_res'], 3)
