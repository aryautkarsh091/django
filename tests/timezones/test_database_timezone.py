"""
Tests for database-specific TIME_ZONE setting in DATABASES configuration.
Tests that date lookups and datetime operations respect the database timezone
when it differs from the global Django timezone.
"""
from datetime import datetime

import pytz

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import Event


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatabaseTimezoneTests(TestCase):
    """
    Test that database timezone settings are properly used for date operations.

    When USE_TZ is True and the database doesn't support time zones
    (e.g. SQLite, MySQL, Oracle), Django reads and writes datetimes in local
    time according to the database's TIME_ZONE setting.

    The issue fixed by this test is that date lookups were always converting
    from UTC instead of from the database timezone, causing incorrect results.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Save original timezone setting
        cls.original_db_tz = connection.settings_dict.get('TIME_ZONE')

    @classmethod
    def tearDownClass(cls):
        # Restore original timezone
        if cls.original_db_tz is not None:
            connection.settings_dict['TIME_ZONE'] = cls.original_db_tz
        else:
            connection.settings_dict.pop('TIME_ZONE', None)
        # Clear cached property
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name
        super().tearDownClass()

    def setUp(self):
        """Create test data with known datetime values."""
        # Create an aware datetime in Europe/Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        # 2017-07-06 20:50:00 in Paris (CEST, UTC+2)
        self.dt_paris = paris_tz.localize(datetime(2017, 7, 6, 20, 50, 0))

        # Create event
        self.event = Event.objects.create(
            dt=self.dt_paris,
        )

    def test_date_lookup_with_matching_db_timezone(self):
        """
        Test that date lookup works when database timezone matches Django timezone.

        This is the scenario from the bug report where both the global TIME_ZONE
        and the database TIME_ZONE are set to 'Europe/Paris'.
        """
        # Set database timezone to match Django timezone
        connection.settings_dict['TIME_ZONE'] = 'Europe/Paris'
        # Clear cached timezone properties
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # The datetime is 2017-07-06 20:50:00 in Paris
        # So filtering by date 2017-07-06 should find it
        qs = Event.objects.filter(dt__date=self.dt_paris.date())
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.event)

    def test_date_lookup_with_utc_db_timezone(self):
        """
        Test that date lookup works when database timezone is UTC.

        When database stores in UTC but Django timezone is Europe/Paris,
        the conversion should properly account for this.
        """
        # Set database timezone to UTC
        connection.settings_dict['TIME_ZONE'] = None  # None means UTC
        # Clear cached timezone properties
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # The datetime 2017-07-06 20:50:00 CEST is 2017-07-06 18:50:00 UTC
        # When stored in UTC and queried with Paris timezone, the date lookup
        # should still work correctly
        qs = Event.objects.filter(dt__date=self.dt_paris.date())
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.event)

    def test_date_extract_with_matching_db_timezone(self):
        """Test that date extraction works with matching timezones."""
        connection.settings_dict['TIME_ZONE'] = 'Europe/Paris'
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # Extract day should return 6
        qs = Event.objects.filter(dt__day=6)
        self.assertEqual(qs.count(), 1)

        # Extract hour should return 20
        qs = Event.objects.filter(dt__hour=20)
        self.assertEqual(qs.count(), 1)

    def test_datetime_cast_date_no_conversion_when_same_tz(self):
        """
        Test optimization: when database and Django timezones match,
        no timezone conversion should be performed in the SQL.
        """
        connection.settings_dict['TIME_ZONE'] = 'Europe/Paris'
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        qs = Event.objects.filter(dt__date=self.dt_paris.date())
        sql = str(qs.query).upper()

        # For MySQL, CONVERT_TZ should not appear when timezones match
        if connection.vendor == 'mysql':
            self.assertNotIn('CONVERT_TZ', sql)
        # For Oracle, AT TIME ZONE should not appear when timezones match
        elif connection.vendor == 'oracle':
            # Should just use TRUNC without timezone conversion
            self.assertIn('TRUNC', sql)
            # Count AT TIME ZONE occurrences - there might be one for the initial FROM_TZ
            # but should not have double conversion
            at_tz_count = sql.count('AT TIME ZONE')
            self.assertLessEqual(at_tz_count, 0)

    def test_datetime_trunc_with_different_db_timezone(self):
        """Test that datetime truncation respects database timezone."""
        # Set database to store in a different timezone
        connection.settings_dict['TIME_ZONE'] = 'America/New_York'
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # Create a datetime that crosses date boundary between timezones
        # 2017-07-06 23:00:00 in New York is 2017-07-07 05:00:00 in Paris
        ny_tz = pytz.timezone('America/New_York')
        dt_ny = ny_tz.localize(datetime(2017, 7, 6, 23, 0, 0))

        event2 = Event.objects.create(dt=dt_ny)

        # When querying with date lookup in Paris timezone
        # This should find the event on July 7th, not July 6th
        paris_tz = pytz.timezone('Europe/Paris')
        dt_paris_7th = paris_tz.localize(datetime(2017, 7, 7, 0, 0, 0))

        qs = Event.objects.filter(dt__date=dt_paris_7th.date())
        self.assertIn(event2, qs)

    def test_date_lookup_near_midnight(self):
        """
        Test date lookups near midnight to ensure proper timezone handling.

        This is a critical edge case where incorrect timezone conversion
        can cause dates to be off by one day.
        """
        connection.settings_dict['TIME_ZONE'] = 'Europe/Paris'
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # Create event at 23:59 in Paris
        paris_tz = pytz.timezone('Europe/Paris')
        dt_late = paris_tz.localize(datetime(2017, 7, 6, 23, 59, 59))
        event_late = Event.objects.create(dt=dt_late)

        # Should find it when filtering by that date
        qs = Event.objects.filter(dt__date=dt_late.date())
        self.assertIn(event_late, qs)

        # Should not find it when filtering by next day
        dt_next = paris_tz.localize(datetime(2017, 7, 7, 0, 0, 0))
        qs = Event.objects.filter(dt__date=dt_next.date())
        self.assertNotIn(event_late, qs)
