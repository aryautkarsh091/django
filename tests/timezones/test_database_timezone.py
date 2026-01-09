"""
Tests for database-specific TIME_ZONE setting.

These tests verify that the TIME_ZONE value in DATABASES settings is used
correctly when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

import pytz

from django.db import connection
from django.test import TestCase, override_settings, skipIfDBFeature, skipUnlessDBFeature
from django.test.utils import requires_tz_support
from django.utils import timezone

from .models import Event


# These tests use the Europe/Paris timezone for both Django and database settings
# to test the scenario where they should match.
PARIS = pytz.timezone('Europe/Paris')
UTC = timezone.utc


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
@skipUnlessDBFeature('supports_timezones')
class DatabaseTimezoneSupportedTests(TestCase):
    """
    Tests for databases that support timezones (PostgreSQL).
    These databases don't need the TIME_ZONE setting because they store
    timezone-aware datetimes natively.
    """

    @requires_tz_support
    def test_date_lookup_with_native_timezone_support(self):
        """
        Databases with native timezone support should work correctly
        regardless of the TIME_ZONE setting.
        """
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50), PARIS)
        Event.objects.create(dt=dt)

        # Should work with date lookup
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())


@override_settings(
    TIME_ZONE='Europe/Paris',
    USE_TZ=True,
)
@skipIfDBFeature('supports_timezones')
class DatabaseTimezoneNotSupportedTests(TestCase):
    """
    Tests for databases that don't support timezones (MySQL, SQLite, Oracle).
    These databases store naive datetimes and need the TIME_ZONE setting.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Store the original database timezone
        cls.original_db_timezone = connection.settings_dict.get('TIME_ZONE')

    @classmethod
    def tearDownClass(cls):
        # Restore the original database timezone
        if cls.original_db_timezone is not None:
            connection.settings_dict['TIME_ZONE'] = cls.original_db_timezone
        elif 'TIME_ZONE' in connection.settings_dict:
            del connection.settings_dict['TIME_ZONE']
        # Clear the cached timezone properties
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        # Set database timezone to Europe/Paris (same as Django timezone)
        connection.settings_dict['TIME_ZONE'] = 'Europe/Paris'
        # Clear the cached timezone properties to force recalculation
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

    def tearDown(self):
        # Clear the cached timezone properties
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name
        super().tearDown()

    @requires_tz_support
    def test_date_lookup_with_matching_timezone(self):
        """
        When database TIME_ZONE matches Django TIME_ZONE,
        date lookups should work correctly.

        This is the main bug fix: previously, the conversion was always
        from UTC to Django timezone, but it should be from database timezone
        to Django timezone.
        """
        # Create an event at 20:50 Paris time
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50), PARIS)
        Event.objects.create(dt=dt)

        # The date lookup should work because we're converting from Paris to Paris
        # (i.e., no conversion needed)
        self.assertTrue(
            Event.objects.filter(dt__date=dt.date()).exists(),
            "Date lookup should work when database TIME_ZONE matches Django TIME_ZONE"
        )

    @requires_tz_support
    def test_date_lookup_with_different_timezone(self):
        """
        When database TIME_ZONE differs from Django TIME_ZONE,
        date lookups should convert correctly.
        """
        # Set database timezone to UTC
        connection.settings_dict['TIME_ZONE'] = 'UTC'
        # Clear cached properties
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # Create an event at 20:50 Paris time (18:50 UTC)
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50), PARIS)
        Event.objects.create(dt=dt)

        # The database stores it as 18:50 (UTC)
        # The date lookup should convert from UTC to Paris time
        self.assertTrue(
            Event.objects.filter(dt__date=dt.date()).exists(),
            "Date lookup should convert from database TIME_ZONE to Django TIME_ZONE"
        )

    @requires_tz_support
    def test_time_lookup_with_matching_timezone(self):
        """
        Time lookups should also respect the database TIME_ZONE setting.
        """
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50, 30), PARIS)
        Event.objects.create(dt=dt)

        # The time lookup should work
        self.assertTrue(
            Event.objects.filter(dt__time=dt.time()).exists(),
            "Time lookup should work when database TIME_ZONE matches Django TIME_ZONE"
        )

    @requires_tz_support
    def test_hour_extract_with_matching_timezone(self):
        """
        Hour extraction should respect the database TIME_ZONE setting.
        """
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50, 30), PARIS)
        Event.objects.create(dt=dt)

        # Extract the hour in Paris time
        self.assertTrue(
            Event.objects.filter(dt__hour=20).exists(),
            "Hour extraction should work when database TIME_ZONE matches Django TIME_ZONE"
        )

    @requires_tz_support
    def test_date_trunc_with_matching_timezone(self):
        """
        Date truncation should respect the database TIME_ZONE setting.
        """
        from django.db.models.functions import TruncDate

        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50, 30), PARIS)
        Event.objects.create(dt=dt)

        # Truncate to date in Paris time
        event = Event.objects.annotate(date=TruncDate('dt')).first()
        self.assertEqual(event.date, datetime.date(2017, 7, 6))

    @requires_tz_support
    def test_datetime_exact_lookup(self):
        """
        Exact datetime lookups should work correctly.
        This is the baseline case that already worked before the fix.
        """
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50), PARIS)
        Event.objects.create(dt=dt)

        # Exact lookup should work
        self.assertTrue(
            Event.objects.filter(dt=dt).exists(),
            "Exact datetime lookup should work"
        )

    @requires_tz_support
    def test_date_lookup_near_midnight(self):
        """
        Test date lookup near midnight to ensure timezone conversion is correct.
        """
        # Create an event at 23:30 Paris time
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 23, 30), PARIS)
        Event.objects.create(dt=dt)

        # Should match the date in Paris timezone
        self.assertTrue(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists(),
            "Should match the date in Paris timezone"
        )

        # Should not match the next day
        self.assertFalse(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 7)).exists(),
            "Should not match the next day"
        )

    @requires_tz_support
    def test_database_timezone_defaults_to_utc(self):
        """
        When database TIME_ZONE is not set, it should default to UTC.
        """
        # Remove database timezone setting
        if 'TIME_ZONE' in connection.settings_dict:
            del connection.settings_dict['TIME_ZONE']
        # Clear cached properties
        if hasattr(connection, '_timezone'):
            del connection._timezone
        if hasattr(connection, '_timezone_name'):
            del connection._timezone_name

        # Verify it defaults to UTC
        self.assertEqual(connection.timezone_name, 'UTC')
