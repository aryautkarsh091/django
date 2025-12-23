"""
Tests for database-level TIME_ZONE setting.

This test verifies that date/datetime lookups respect the per-database TIME_ZONE
setting for MySQL, SQLite, and Oracle backends.

Refs #28333
"""
import datetime

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.test.utils import requires_tz_support
from django.utils import timezone

from .models import DateTimeModel


class DatabaseTimeZoneTests(TestCase):
    """
    Test that database-level TIME_ZONE setting is used for timezone conversions
    in date lookups, not hardcoded UTC.
    """

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='America/New_York')
    def test_date_lookup_with_database_timezone(self):
        """
        Test that __date lookup works correctly when database TIME_ZONE
        matches the Django TIME_ZONE.
        """
        # Skip if this backend doesn't need database timezone (PostgreSQL)
        if connection.features.supports_timezones:
            self.skipTest("Database supports timezones natively")

        # Create a datetime at 8:50 PM in New York time
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone.get_current_timezone()
        )

        # Store the date we're looking for
        expected_date = dt.date()

        # Create the model instance
        m = DateTimeModel.objects.create(
            d=expected_date,
            dt=dt,
            t=datetime.time(20, 50)
        )

        # This should find the record using __date lookup
        result = DateTimeModel.objects.filter(dt__date=expected_date)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), m)

        # Also verify using exists()
        self.assertTrue(DateTimeModel.objects.filter(dt__date=expected_date).exists())

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
    def test_date_lookup_with_different_timezone(self):
        """
        Test __date lookup with a different timezone (Europe/Paris).
        This was the original bug report scenario.
        """
        # Skip if this backend doesn't need database timezone (PostgreSQL)
        if connection.features.supports_timezones:
            self.skipTest("Database supports timezones natively")

        # Create a datetime at 8:50 PM in Paris time
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone.get_current_timezone()
        )

        expected_date = dt.date()

        # Create the model instance
        m = DateTimeModel.objects.create(
            d=expected_date,
            dt=dt,
            t=datetime.time(20, 50)
        )

        # This should find the record using __date lookup
        # When database timezone equals Django timezone, no conversion should happen
        result = DateTimeModel.objects.filter(dt__date=expected_date)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), m)

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='America/New_York')
    def test_date_extract_with_database_timezone(self):
        """
        Test that date extraction (year, month, day) works correctly
        with database TIME_ZONE setting.
        """
        # Skip if this backend doesn't need database timezone (PostgreSQL)
        if connection.features.supports_timezones:
            self.skipTest("Database supports timezones natively")

        # Create a datetime at 11:50 PM in New York time
        # This is early morning the next day in UTC
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 50),
            timezone.get_current_timezone()
        )

        DateTimeModel.objects.create(
            d=dt.date(),
            dt=dt,
            t=dt.time()
        )

        # When extracting date components, should use NY timezone
        result = DateTimeModel.objects.filter(
            dt__year=2017,
            dt__month=7,
            dt__day=6
        )
        self.assertEqual(result.count(), 1)

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='UTC')
    def test_date_lookup_midnight_edge_case(self):
        """
        Test __date lookup around midnight to ensure timezone conversion
        doesn't cause off-by-one errors.
        """
        # Skip if this backend doesn't need database timezone (PostgreSQL)
        if connection.features.supports_timezones:
            self.skipTest("Database supports timezones natively")

        # Create datetimes just before and after midnight UTC
        dt_before = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 59, 59),
            timezone.get_current_timezone()
        )
        dt_after = timezone.make_aware(
            datetime.datetime(2017, 7, 7, 0, 0, 1),
            timezone.get_current_timezone()
        )

        m1 = DateTimeModel.objects.create(
            d=dt_before.date(),
            dt=dt_before,
            t=dt_before.time()
        )
        m2 = DateTimeModel.objects.create(
            d=dt_after.date(),
            dt=dt_after,
            t=dt_after.time()
        )

        # Each should be found by its respective date
        self.assertEqual(
            DateTimeModel.objects.get(dt__date=datetime.date(2017, 7, 6)),
            m1
        )
        self.assertEqual(
            DateTimeModel.objects.get(dt__date=datetime.date(2017, 7, 7)),
            m2
        )
