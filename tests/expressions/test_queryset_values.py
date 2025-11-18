from django.db.models import F, IntegerField, Sum, Value
from django.db.models.expressions import ExpressionWrapper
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

    def test_constant_expression_wrapper_group_by(self):
        """
        Test that constant expressions wrapped in ExpressionWrapper are not
        included in GROUP BY clause.
        Regression test for ticket #XXXXX.
        """
        # Test with ExpressionWrapper wrapping a Value
        result = Company.objects.annotate(
            expr_res=ExpressionWrapper(Value(3), output_field=IntegerField())
        ).values('expr_res', 'num_employees').annotate(sum_chairs=Sum('num_chairs'))

        # This should work without raising a database error
        # The constant should not be in GROUP BY clause
        result_list = list(result.order_by('num_employees'))

        # Verify that we get the expected results grouped by num_employees
        self.assertEqual(len(result_list), 3)
        for item in result_list:
            self.assertEqual(item['expr_res'], 3)

    def test_direct_value_group_by(self):
        """
        Test that direct Value expressions (without ExpressionWrapper) are
        correctly excluded from GROUP BY clause.
        """
        # This should work (and already does in the current codebase)
        result = Company.objects.annotate(
            expr_res=Value(3, output_field=IntegerField())
        ).values('expr_res', 'num_employees').annotate(sum_chairs=Sum('num_chairs'))

        result_list = list(result.order_by('num_employees'))

        # Verify that we get the expected results grouped by num_employees
        self.assertEqual(len(result_list), 3)
        for item in result_list:
            self.assertEqual(item['expr_res'], 3)

    def test_expression_wrapper_with_non_constant_group_by(self):
        """
        Test that non-constant expressions wrapped in ExpressionWrapper are
        correctly included in GROUP BY clause.
        """
        result = Company.objects.annotate(
            doubled_employees=ExpressionWrapper(F('num_employees') * 2, output_field=IntegerField())
        ).values('doubled_employees').annotate(sum_chairs=Sum('num_chairs'))

        result_list = list(result.order_by('doubled_employees'))

        # Should be grouped by the doubled_employees expression
        self.assertEqual(len(result_list), 3)
        expected_values = [6, 64, 4600]  # 3*2, 32*2, 2300*2
        self.assertEqual([r['doubled_employees'] for r in result_list], expected_values)
