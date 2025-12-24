"""
Test to verify that COUNT(DISTINCT CASE ...) generates correct SQL.
This test checks that the space between DISTINCT and CASE is present.
"""
from django.db import connection
from django.db.models import Case, Count, When, Q, Value, IntegerField
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from .models import Author


class CountDistinctCaseSQLTest(TestCase):
    """Test SQL generation for COUNT(DISTINCT CASE ...) syntax."""

    @classmethod
    def setUpTestData(cls):
        cls.a1 = Author.objects.create(name='test', age=40)
        cls.a2 = Author.objects.create(name='test2', age=60)
        cls.a3 = Author.objects.create(name='test3', age=100)

    def test_distinct_case_sql_has_space(self):
        """Verify that DISTINCT and CASE have a space between them in SQL."""
        with CaptureQueriesContext(connection) as queries:
            Author.objects.aggregate(
                count=Count(
                    Case(When(age__gte=40, then='id'), output_field=IntegerField()),
                    distinct=True
                )
            )

        self.assertEqual(len(queries), 1)
        sql = queries[0]['sql'].upper()

        # The bug would produce 'DISTINCTCASE' without a space
        self.assertNotIn('DISTINCTCASE', sql,
            "SQL should not contain 'DISTINCTCASE' without a space")

        # Verify the correct format is present
        self.assertIn('DISTINCT', sql,
            "SQL should contain DISTINCT keyword")

    def test_distinct_case_with_filter_sql_has_space(self):
        """Verify DISTINCT and CASE have space when filter is also used."""
        with CaptureQueriesContext(connection) as queries:
            Author.objects.aggregate(
                count=Count(
                    Case(When(age__gte=40, then='id'), output_field=IntegerField()),
                    distinct=True,
                    filter=Q(name__startswith='test')
                )
            )

        self.assertEqual(len(queries), 1)
        sql = queries[0]['sql'].upper()

        # The bug would produce 'DISTINCTCASE' without a space
        self.assertNotIn('DISTINCTCASE', sql,
            "SQL should not contain 'DISTINCTCASE' without a space")

        # Verify the correct format is present
        self.assertIn('DISTINCT', sql,
            "SQL should contain DISTINCT keyword")
