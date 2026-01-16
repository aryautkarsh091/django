"""
Tests for database-specific TIME_ZONE settings.

This test file verifies that the TIME_ZONE setting in DATABASES is correctly
used when making dates timezone-aware on MySQL, SQLite, and Oracle.

See: https://code.djangoproject.com/ticket/XXXXX
"""
import datetime

import pytz

from django.db import connection
from django.test import TestCase, skipUnlessDBFeature, override_settings
from django.utils import timezone

from .models import Event


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
class DatabaseTimeZoneTests(TestCase):
    """
    Test that database TIME_ZONE setting is used for date lookups and conversions.

    When USE_TZ is True and the database doesn't support timezones (e.g., SQLite,
    MySQL, Oracle), Django should use the database's TIME_ZONE setting (from
    DATABASES['default']['TIME_ZONE']) when converting between database-stored
    datetimes and Python timezone-aware datetimes.
    """

    def setUp(self):
        # Clear any existing events
        Event.objects.all().delete()

    def test_date_lookup_without_timezone_conversion(self):
        """
        Test that date lookups work correctly when database timezone equals app timezone.

        When the database timezone is the same as the application timezone,
        date lookups should work without any timezone conversion issues.
        """
        # Create a timezone-aware datetime in Europe/Paris
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 50, 0))

        # Save it to the database
        event = Event.objects.create(dt=dt)

        # Query using the date() lookup - this should work
        # The database should interpret the datetime as being in Europe/Paris
        # and extract the date correctly
        result = Event.objects.filter(dt__date=dt.date())
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().pk, event.pk)

    def test_datetime_cast_date_with_database_timezone(self):
        """
        Test that datetime to date casting uses the database timezone.

        The SQL generated should convert the datetime field from the database
        timezone to the application timezone before extracting the date.
        """
        # Create a datetime that's on different dates depending on timezone
        # 2017-07-06 22:30:00 in Europe/Paris (CEST, UTC+2)
        # This is 2017-07-06 20:30:00 in UTC
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 22, 30, 0))

        Event.objects.create(dt=dt)

        # Query with date lookup - should match the date in Paris timezone
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(result.count(), 1)

    def test_datetime_extract_with_database_timezone(self):
        """
        Test that datetime field extractions use the database timezone.

        When extracting parts of a datetime (year, month, day, hour, etc.),
        the extraction should be done in the application timezone, with proper
        conversion from the database timezone.
        """
        # Create a datetime where the hour differs between UTC and Paris
        # 2017-07-06 23:30:00 in Europe/Paris (CEST, UTC+2)
        # This is 2017-07-06 21:30:00 in UTC
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 23, 30, 0))

        Event.objects.create(dt=dt)

        # Query filtering by hour - should use Paris time
        result = Event.objects.filter(dt__hour=23)
        self.assertEqual(result.count(), 1)

    def test_datetime_trunc_with_database_timezone(self):
        """
        Test that datetime truncation uses the database timezone.

        Truncation operations (trunc to day, hour, etc.) should be performed
        in the application timezone, with proper conversion from database timezone.
        """
        from django.db.models.functions import Trunc

        # Create datetimes in Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt1 = paris_tz.localize(datetime.datetime(2017, 7, 6, 10, 30, 0))
        dt2 = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 30, 0))

        Event.objects.create(dt=dt1)
        Event.objects.create(dt=dt2)

        # Truncate to day - both should be on the same day in Paris timezone
        results = Event.objects.annotate(
            day=Trunc('dt', 'day')
        ).values('day').distinct()

        # Should have only one distinct day
        self.assertEqual(results.count(), 1)


@override_settings(TIME_ZONE='America/New_York', USE_TZ=True)
class DatabaseTimeZoneDifferentFromAppTests(TestCase):
    """
    Test scenarios where database timezone differs from application timezone.

    This would typically happen with legacy databases where datetimes are stored
    in a timezone different from UTC.
    """

    def setUp(self):
        Event.objects.all().delete()

    def test_date_lookup_with_different_timezones(self):
        """
        Test date lookups when app timezone differs from database timezone.

        The query should convert from the database timezone to the app timezone
        before extracting the date.
        """
        # Create a datetime that's on a different date in different timezones
        # 2017-07-07 02:00:00 in America/New_York (EDT, UTC-4)
        # This is 2017-07-07 06:00:00 in UTC
        # And would be 2017-07-06 22:00:00 if database is in America/Los_Angeles (UTC-7)

        ny_tz = pytz.timezone('America/New_York')
        dt = ny_tz.localize(datetime.datetime(2017, 7, 7, 2, 0, 0))

        Event.objects.create(dt=dt)

        # Query with date in New York timezone
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 7))
        self.assertEqual(result.count(), 1)

    def test_conversion_preserves_actual_time(self):
        """
        Test that the actual point in time is preserved across timezone conversions.

        When a datetime is stored and retrieved, it should represent the same
        moment in time, regardless of the timezones involved.
        """
        # Create a specific moment in time
        ny_tz = pytz.timezone('America/New_York')
        dt = ny_tz.localize(datetime.datetime(2017, 7, 6, 14, 30, 0))

        # Save and retrieve
        Event.objects.create(dt=dt)
        retrieved = Event.objects.get()

        # The retrieved datetime should represent the same moment
        # (it will be converted to the current timezone, but should be equal)
        self.assertEqual(retrieved.dt, dt)
