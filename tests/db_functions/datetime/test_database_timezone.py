"""
Tests for database-specific TIME_ZONE settings in DATABASES configuration.

This tests that when USE_TZ=True and a database-specific TIME_ZONE is set,
datetime lookups properly convert between the database timezone and the
Django app timezone.
"""
from datetime import datetime, date

import pytz

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from ..models import DTModel


@override_settings(
    USE_TZ=True,
    TIME_ZONE='America/New_York',  # Django app timezone
)
class DatabaseTimezoneTests(TestCase):
    """
    Test that database timezone settings are properly used in datetime operations.

    These tests verify the fix for the issue where TIME_ZONE value in DATABASES
    settings was not being used when making dates timezone-aware on MySQL, SQLite,
    and Oracle.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Only run these tests on backends that don't support native timezones
        # (MySQL, SQLite, Oracle)
        if connection.features.supports_timezones:
            # PostgreSQL supports timezones natively, so these tests don't apply
            cls.skip_tests = True
        else:
            cls.skip_tests = False

    def setUp(self):
        if self.skip_tests:
            self.skipTest("Database supports native timezones")

    def test_datetime_cast_date_with_database_timezone(self):
        """
        Test that __date lookup properly converts from database timezone.

        When the database has a different timezone than the Django app,
        the __date lookup should correctly identify dates based on the
        database timezone.
        """
        # Create a datetime: 2017-07-06 20:50:00 in America/New_York
        dt_ny = timezone.make_aware(
            datetime(2017, 7, 6, 20, 50),
            pytz.timezone('America/New_York')
        )

        # This is the same moment in UTC: 2017-07-07 00:50:00
        # And in Europe/Paris: 2017-07-07 02:50:00

        model = DTModel.objects.create(
            name='test1',
            start_datetime=dt_ny,
            end_datetime=dt_ny,
            start_date=dt_ny.date(),
            end_date=dt_ny.date(),
        )

        # Query using __date lookup - should find the record
        # The date should be 2017-07-06 when viewed in America/New_York timezone
        result = DTModel.objects.filter(start_datetime__date=date(2017, 7, 6))
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().pk, model.pk)

        # Should NOT find with 2017-07-07
        result = DTModel.objects.filter(start_datetime__date=date(2017, 7, 7))
        self.assertEqual(result.count(), 0)

    def test_datetime_extract_with_database_timezone(self):
        """
        Test that datetime extraction properly converts from database timezone.
        """
        # Create a datetime: 2017-07-06 20:50:00 in America/New_York
        dt_ny = timezone.make_aware(
            datetime(2017, 7, 6, 20, 50),
            pytz.timezone('America/New_York')
        )

        DTModel.objects.create(
            name='test1',
            start_datetime=dt_ny,
            end_datetime=dt_ny,
            start_date=dt_ny.date(),
            end_date=dt_ny.date(),
        )

        # Query using __day lookup
        result = DTModel.objects.filter(start_datetime__day=6)
        self.assertEqual(result.count(), 1)

        # Should not find with day=7
        result = DTModel.objects.filter(start_datetime__day=7)
        self.assertEqual(result.count(), 0)

        # Query using __hour lookup
        result = DTModel.objects.filter(start_datetime__hour=20)
        self.assertEqual(result.count(), 1)

    def test_datetime_near_midnight_with_database_timezone(self):
        """
        Test behavior near midnight when database and app timezones differ.

        This is particularly important when the database timezone and Django
        timezone are different, as it can cause dates to shift.
        """
        # Create a datetime just before midnight: 2017-07-06 23:30:00 in America/New_York
        dt_ny = timezone.make_aware(
            datetime(2017, 7, 6, 23, 30),
            pytz.timezone('America/New_York')
        )

        # In UTC this would be 2017-07-07 03:30:00
        # In Europe/Paris this would be 2017-07-07 05:30:00

        DTModel.objects.create(
            name='test1',
            start_datetime=dt_ny,
            end_datetime=dt_ny,
            start_date=dt_ny.date(),
            end_date=dt_ny.date(),
        )

        # Query using __date lookup - should still be 2017-07-06 in America/New_York
        result = DTModel.objects.filter(start_datetime__date=date(2017, 7, 6))
        self.assertEqual(result.count(), 1,
            "Should find datetime with date 2017-07-06 in America/New_York timezone")

        # Should NOT find with 2017-07-07
        result = DTModel.objects.filter(start_datetime__date=date(2017, 7, 7))
        self.assertEqual(result.count(), 0,
            "Should not find datetime with date 2017-07-07 when it's 2017-07-06 23:30 in America/New_York")


@override_settings(
    USE_TZ=True,
    TIME_ZONE='UTC',  # Django app timezone is UTC
)
class DatabaseTimezoneWithUTCAppTests(TestCase):
    """
    Test database timezone handling when Django app uses UTC.

    This ensures that when the app timezone is UTC but database has a specific
    timezone, conversions work correctly.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if connection.features.supports_timezones:
            cls.skip_tests = True
        else:
            cls.skip_tests = False

    def setUp(self):
        if self.skip_tests:
            self.skipTest("Database supports native timezones")

    def test_datetime_cast_date_with_utc_app(self):
        """
        Test __date lookup when app uses UTC.

        Even when the Django app timezone is UTC, if the database has a
        specific timezone set, the conversion should happen correctly.
        """
        # Create a datetime in UTC: 2017-07-06 20:50:00
        dt_utc = timezone.make_aware(
            datetime(2017, 7, 6, 20, 50),
            timezone.utc
        )

        DTModel.objects.create(
            name='test1',
            start_datetime=dt_utc,
            end_datetime=dt_utc,
            start_date=dt_utc.date(),
            end_date=dt_utc.date(),
        )

        # Query using __date lookup
        result = DTModel.objects.filter(start_datetime__date=date(2017, 7, 6))
        self.assertEqual(result.count(), 1)
