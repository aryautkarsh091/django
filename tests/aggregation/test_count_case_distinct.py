"""
Test for Count + Case + distinct SQL generation bug
"""
import datetime
from decimal import Decimal

from django.db.models import Case, Count, Sum, When, IntegerField, Q
from django.test import TestCase

from .models import Author, Book, Publisher


class CountCaseDistinctTests(TestCase):
    """Test that Count with Case and distinct generates correct SQL"""

    @classmethod
    def setUpTestData(cls):
        cls.a1 = Author.objects.create(name='Author 1', age=30)
        cls.a2 = Author.objects.create(name='Author 2', age=40)
        cls.p1 = Publisher.objects.create(name='Publisher 1', num_awards=3)
        cls.b1 = Book.objects.create(
            isbn='1111111111', name='Book 1',
            pages=100, rating=4.5, price=Decimal('10.00'),
            contact=cls.a1, publisher=cls.p1,
            pubdate=datetime.date(2020, 1, 1)
        )
        cls.b2 = Book.objects.create(
            isbn='2222222222', name='Book 2',
            pages=200, rating=3.5, price=Decimal('20.00'),
            contact=cls.a2, publisher=cls.p1,
            pubdate=datetime.date(2020, 2, 1)
        )
        cls.b3 = Book.objects.create(
            isbn='3333333333', name='Book 3',
            pages=300, rating=4.0, price=Decimal('30.00'),
            contact=cls.a1, publisher=cls.p1,
            pubdate=datetime.date(2020, 3, 1)
        )

    def test_count_with_case_and_distinct(self):
        """
        Test that Count annotation with both Case condition and distinct=True
        generates correct SQL with a space between DISTINCT and CASE.
        """
        # This should generate SQL like: COUNT(DISTINCT CASE WHEN ...)
        # Bug: it incorrectly generates: COUNT(DISTINCTCASE WHEN ...)
        qs = Book.objects.annotate(
            count=Count(
                Case(
                    When(rating__gte=4.0, then=1),
                    output_field=IntegerField(),
                ),
                distinct=True
            )
        )

        # Get the SQL
        sql = str(qs.query)

        # Check that the bug is fixed - there should be a space between DISTINCT and CASE
        self.assertNotIn('DISTINCTCASE', sql,
                         'SQL should not contain DISTINCTCASE (missing space)')
        self.assertIn('DISTINCT CASE', sql,
                      'SQL should contain "DISTINCT CASE" with proper spacing')

    def test_count_case_distinct_with_filter(self):
        """
        Test Count with Case, distinct, and filter argument together.
        """
        qs = Book.objects.annotate(
            count=Count(
                Case(
                    When(rating__gte=4.0, then='id'),
                    output_field=IntegerField(),
                ),
                distinct=True,
                filter=Q(pages__gte=100)
            )
        )

        sql = str(qs.query)
        self.assertNotIn('DISTINCTCASE', sql)

    def test_count_case_distinct_aggregate(self):
        """
        Test Count with Case and distinct in aggregate() call.
        """
        result = Book.objects.aggregate(
            high_rated_count=Count(
                Case(
                    When(rating__gte=4.0, then='id'),
                    output_field=IntegerField(),
                ),
                distinct=True
            )
        )

        # Should not raise any SQL errors
        self.assertIsNotNone(result['high_rated_count'])

    def test_sum_case_distinct(self):
        """
        Test that other aggregates like Sum also work with Case and distinct.
        Note: Sum doesn't support distinct, so this tests only Case works.
        """
        result = Book.objects.aggregate(
            high_rated_pages=Sum(
                Case(
                    When(rating__gte=4.0, then='pages'),
                    output_field=IntegerField(),
                )
            )
        )

        # Should return sum of pages for high-rated books
        self.assertEqual(result['high_rated_pages'], 400)  # b1 (100) + b3 (300)
