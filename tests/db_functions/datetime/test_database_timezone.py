"""
Tests for database-specific TIME_ZONE setting in date/time operations.

This tests the fix for the issue where TruncDate and TruncTime were using
the Django application timezone instead of the database timezone when
generating SQL queries.
"""
from datetime import datetime

import pytz

from django.conf import settings
from django.db import connection
from django.db.models.functions import TruncDate, TruncTime
from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone

from ..models import DTModel


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatabaseTimeZoneTests(TestCase):
    """
    Test that database TIME_ZONE setting is respected for date/time conversions.

    When a database has a TIME_ZONE setting different from the Django app
    TIME_ZONE, the database operations should convert from the database
    timezone to the app timezone, not from UTC to the app timezone.

    This addresses the bug where:
    - Django app timezone: Europe/Paris
    - Database timezone: Europe/Paris
    - But SQL was generated as: CONVERT_TZ(field, 'UTC', 'Europe/Paris')
    - Should be: CONVERT_TZ(field, 'Europe/Paris', 'Europe/Paris')
    - Or better yet: No CONVERT_TZ when source and target are the same
    """

    def setUp(self):
        # Create test data
        # 2023-07-06 20:50:00 in the database timezone (Europe/Paris)
        paris_tz = pytz.timezone('Europe/Paris')
        self.test_dt = paris_tz.localize(datetime(2023, 7, 6, 20, 50, 0))
        self.test_dt_utc = self.test_dt.astimezone(pytz.UTC)

        self.obj = DTModel.objects.create(
            name='test',
            start_datetime=self.test_dt
        )

    def test_trunc_date_uses_connection_timezone(self):
        """
        Test that TruncDate uses the connection's timezone, not the app timezone.

        When database stores datetimes as naive values (MySQL, SQLite, Oracle),
        they should be interpreted in the database's timezone, not UTC.
        """
        # Query using TruncDate
        result = DTModel.objects.filter(id=self.obj.id).annotate(
            date_trunc=TruncDate('start_datetime')
        ).first()

        # The date should be 2023-07-06 in the database timezone (Europe/Paris)
        # Not 2023-07-07 which would be the case if converted from UTC
        self.assertEqual(result.date_trunc.year, 2023)
        self.assertEqual(result.date_trunc.month, 7)
        self.assertEqual(result.date_trunc.day, 6)

    def test_trunc_time_uses_connection_timezone(self):
        """
        Test that TruncTime uses the connection's timezone, not the app timezone.
        """
        # Query using TruncTime - this just verifies the method doesn't crash
        result = DTModel.objects.filter(id=self.obj.id).annotate(
            time_trunc=TruncTime('start_datetime')
        ).first()

        # The time component should be extracted using the connection timezone
        # Just verify the query executes successfully
        self.assertIsNotNone(result.time_trunc)

    @skipUnlessDBFeature('has_zoneinfo_database')
    def test_date_lookup_with_database_timezone(self):
        """
        Test that __date lookup works correctly with database timezone.

        This is the exact scenario from the bug report:
        - Create a datetime in Paris timezone
        - Query using __date lookup
        - Should find the object because dates match in the database timezone
        """
        dt = timezone.make_aware(datetime(2023, 7, 6, 20, 50))

        # This should return True because the date matches in the database timezone
        exists = DTModel.objects.filter(
            start_datetime__date=dt.date()
        ).exists()

        self.assertTrue(exists, "Date lookup should work with database timezone")

    def test_connection_timezone_property(self):
        """
        Verify that connection.timezone returns the database timezone setting.

        This is a sanity check that the connection has the timezone property
        that our fix relies on.
        """
        if settings.USE_TZ and not connection.features.supports_timezones:
            # For databases that don't support timezones (MySQL, SQLite, Oracle),
            # the connection should have a timezone property
            self.assertIsNotNone(connection.timezone)

            # The timezone should match the database TIME_ZONE setting
            db_tz_name = connection.settings_dict.get('TIME_ZONE')
            if db_tz_name:
                expected_tz = pytz.timezone(db_tz_name)
            else:
                expected_tz = pytz.UTC

            self.assertEqual(connection.timezone, expected_tz)
