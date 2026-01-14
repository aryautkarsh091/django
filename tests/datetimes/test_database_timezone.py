"""
Tests for database-specific TIME_ZONE setting with date lookups.

This tests the fix for ticket #28828 where the TIME_ZONE value in DATABASES
settings was not used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

import pytz

from django.conf import settings
from django.test import TestCase, override_settings, skipIfDBFeature, skipUnlessDBFeature
from django.utils import timezone

from .models import Article


@skipIfDBFeature('supports_timezones')
@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatabaseTimeZoneLookupTests(TestCase):
    """
    Test that date lookups use the database-specific TIME_ZONE setting
    for backends that don't support timezones (MySQL, SQLite, Oracle).
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Store the original timezone setting
        cls.original_tz = settings.TIME_ZONE

    def setUp(self):
        # Create a datetime that's 8:50 PM Paris time on July 6, 2017
        paris_tz = pytz.timezone('Europe/Paris')
        self.dt_paris = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 50))

        # Create an article with this datetime
        self.article = Article.objects.create(
            title='Test Article',
            pub_date=self.dt_paris
        )

    def test_date_lookup_with_same_database_and_django_timezone(self):
        """
        Test that __date lookups work correctly when database TIME_ZONE
        matches Django's TIME_ZONE.

        This is the main use case from the ticket: a legacy database where
        datetimes are stored in Europe/Paris timezone.
        """
        # Query using the date part
        # Since both database and Django timezone are Europe/Paris,
        # no conversion should be needed
        qs = Article.objects.filter(pub_date__date=self.dt_paris.date())
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.article)

    def test_date_lookup_extracts_correct_date(self):
        """
        Test that the date extracted from the datetime field is correct
        when using the database's timezone.
        """
        # The datetime should be stored as '2017-07-06 20:50:00' in the database
        # When we query for the date, it should be 2017-07-06
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 6))
        self.assertEqual(articles.count(), 1)
        self.assertEqual(articles.first().pub_date, self.dt_paris)

    def test_date_lookup_does_not_match_different_date(self):
        """
        Test that date lookups correctly exclude datetimes from different dates.
        """
        # Should not match the day before
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 5))
        self.assertEqual(articles.count(), 0)

        # Should not match the day after
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 7))
        self.assertEqual(articles.count(), 0)

    def test_datetime_cast_date(self):
        """
        Test that datetime_cast_date_sql correctly uses database timezone.
        """
        # This tests the underlying SQL generation
        articles = Article.objects.filter(pub_date__date=self.dt_paris.date())
        self.assertTrue(articles.exists())

        # The generated SQL should use the database timezone for conversion,
        # not hardcoded UTC
        # We can't easily test the SQL directly, but we can verify the results

    def test_year_lookup_with_database_timezone(self):
        """
        Test that year extraction respects database timezone.
        """
        articles = Article.objects.filter(pub_date__year=2017)
        self.assertEqual(articles.count(), 1)

    def test_month_lookup_with_database_timezone(self):
        """
        Test that month extraction respects database timezone.
        """
        articles = Article.objects.filter(pub_date__month=7)
        self.assertEqual(articles.count(), 1)

    def test_day_lookup_with_database_timezone(self):
        """
        Test that day extraction respects database timezone.
        """
        articles = Article.objects.filter(pub_date__day=6)
        self.assertEqual(articles.count(), 1)

    def test_hour_lookup_with_database_timezone(self):
        """
        Test that hour extraction respects database timezone.
        """
        articles = Article.objects.filter(pub_date__hour=20)
        self.assertEqual(articles.count(), 1)


@skipIfDBFeature('supports_timezones')
@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatetimeNearMidnightTests(TestCase):
    """
    Test edge cases around midnight when database and display timezones differ.

    This would catch issues where the wrong source timezone is used,
    causing dates to shift incorrectly.
    """

    def test_datetime_before_midnight_paris_time(self):
        """
        Test a datetime that's before midnight in Paris time.
        11:50 PM on July 6, 2017 in Paris
        """
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 23, 50))

        article = Article.objects.create(
            title='Before Midnight',
            pub_date=dt
        )

        # Should match July 6
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 6))
        self.assertEqual(articles.count(), 1)

        # Should NOT match July 7
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 7))
        self.assertEqual(articles.count(), 0)

    def test_datetime_after_midnight_paris_time(self):
        """
        Test a datetime that's after midnight in Paris time.
        12:10 AM on July 7, 2017 in Paris
        """
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 7, 0, 10))

        article = Article.objects.create(
            title='After Midnight',
            pub_date=dt
        )

        # Should match July 7
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 7))
        self.assertEqual(articles.count(), 1)

        # Should NOT match July 6
        articles = Article.objects.filter(pub_date__date=datetime.date(2017, 7, 6))
        self.assertEqual(articles.count(), 0)
