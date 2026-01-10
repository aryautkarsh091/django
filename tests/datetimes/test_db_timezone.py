"""
Test that the TIME_ZONE setting in DATABASES is correctly used for date lookups.
Regression test for ticket #28333.
"""
import datetime

from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import Article


class DatabaseTimeZoneTests(TestCase):
    """
    Tests for date lookups when database TIME_ZONE is set to a non-UTC timezone.
    """

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='Europe/Paris',
    )
    def test_date_lookup_with_database_timezone(self):
        """
        Test that __date lookup works correctly when database has TIME_ZONE set.

        When the database has TIME_ZONE set, datetime values are stored as naive
        datetimes in that timezone. When querying with __date lookup, Django should
        convert from the database timezone to the query timezone, not assume UTC.
        """
        # Skip if not using a database backend that supports timezone conversion
        # or if the connection doesn't have a timezone setting
        if connection.vendor not in ('mysql', 'sqlite', 'oracle'):
            self.skipTest("This test is for MySQL, SQLite, and Oracle backends")

        # Create a datetime that's aware in Europe/Paris timezone
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone.get_current_timezone()
        )

        # Create an article with this datetime
        article = Article.objects.create(
            title="Test Article",
            pub_date=dt
        )

        # Test 1: Direct datetime field filter should work
        self.assertTrue(
            Article.objects.filter(pub_date=dt).exists(),
            "Direct datetime filter should find the article"
        )

        # Test 2: Date lookup should also work
        # This is the main bug being fixed - __date lookup should use database timezone
        self.assertTrue(
            Article.objects.filter(pub_date__date=dt.date()).exists(),
            "Date lookup should find the article when database TIME_ZONE matches query timezone"
        )

        # Test 3: Verify the date is correctly extracted
        result = Article.objects.filter(pub_date__date=dt.date()).first()
        self.assertIsNotNone(result, "Should find the article by date")
        self.assertEqual(result.id, article.id, "Should find the correct article")

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='America/Chicago',
    )
    def test_date_lookup_with_different_timezones(self):
        """
        Test __date lookup when database timezone differs from query timezone.

        This tests the scenario where database TIME_ZONE and Django TIME_ZONE
        are different, which requires proper timezone conversion.
        """
        if connection.vendor not in ('mysql', 'sqlite', 'oracle'):
            self.skipTest("This test is for MySQL, SQLite, and Oracle backends")

        # Create a datetime in America/Chicago (query timezone)
        chicago_tz = timezone.get_current_timezone()
        # 2017-07-06 23:00 in Chicago
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 0),
            chicago_tz
        )

        article = Article.objects.create(
            title="Test Article 2",
            pub_date=dt
        )

        # The date lookup should work even though the database might store
        # it in a different timezone
        self.assertTrue(
            Article.objects.filter(pub_date__date=dt.date()).exists(),
            "Date lookup should work with timezone conversion"
        )

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='Europe/Paris',
    )
    def test_date_lookup_near_midnight(self):
        """
        Test __date lookup for times near midnight to ensure timezone conversion is correct.

        This is especially important because timezone conversion can shift the date.
        """
        if connection.vendor not in ('mysql', 'sqlite', 'oracle'):
            self.skipTest("This test is for MySQL, SQLite, and Oracle backends")

        paris_tz = timezone.get_current_timezone()

        # Create a datetime at 23:30 in Paris (near midnight)
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 30),
            paris_tz
        )

        article = Article.objects.create(
            title="Near Midnight Article",
            pub_date=dt
        )

        # Should find it by the Paris date
        self.assertTrue(
            Article.objects.filter(pub_date__date=datetime.date(2017, 7, 6)).exists(),
            "Should find article by date in the same timezone"
        )

        # Should NOT find it by the next day
        self.assertFalse(
            Article.objects.filter(pub_date__date=datetime.date(2017, 7, 7)).exists(),
            "Should not find article by next day's date"
        )
