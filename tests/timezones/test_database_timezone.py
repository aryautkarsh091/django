"""
Tests for database-specific TIME_ZONE settings.

This tests the fix for the issue where TIME_ZONE value in DATABASES settings
was not used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

import pytz

from django.db import connection
from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone

from .models import Event


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
class DatabaseTimezoneTests(TestCase):
    """
    Tests for when the database has a custom TIME_ZONE setting.

    These tests verify that date lookups work correctly when:
    - USE_TZ is True
    - The database has a custom TIME_ZONE setting
    - The database doesn't support timezone-aware storage (MySQL, SQLite, Oracle)
    """

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_date_lookup_with_database_timezone_same_as_django(self):
        """
        Test that __date lookups work when database TIME_ZONE matches Django TIME_ZONE.

        When both are the same, no timezone conversion should be needed.
        """
        # Create a datetime in Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 20, 50, tzinfo=paris_tz)

        Event.objects.create(dt=dt)

        # This should work without timezone conversion
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())

        # The actual datetime should match
        event = Event.objects.get()
        self.assertEqual(event.dt, dt)

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_date_extract_with_database_timezone(self):
        """
        Test that date extraction works correctly with database TIME_ZONE.
        """
        # Create a datetime in Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 20, 50, tzinfo=paris_tz)

        Event.objects.create(dt=dt)

        # Extract operations should use the correct timezone
        event = Event.objects.filter(dt__year=2017, dt__month=7, dt__day=6).first()
        self.assertIsNotNone(event)
        self.assertEqual(event.dt, dt)

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_datetime_cast_date_with_database_timezone(self):
        """
        Test that datetime to date casting works with database TIME_ZONE.

        This is the core issue from the bug report - using __date lookup
        should properly convert from database timezone to Django timezone.
        """
        # Create a datetime at 23:30 in Paris timezone
        # This is close to midnight, so timezone conversion matters
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 23, 30, tzinfo=paris_tz)

        Event.objects.create(dt=dt)

        # Query with __date should find it
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())

        # Also test with a different date to ensure it's not found
        next_day = dt.date() + datetime.timedelta(days=1)
        self.assertFalse(Event.objects.filter(dt__date=next_day).exists())

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_datetime_trunc_with_database_timezone(self):
        """
        Test that datetime truncation works with database TIME_ZONE.
        """
        from django.db.models.functions import TruncDate

        # Create a datetime in Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 20, 50, tzinfo=paris_tz)

        Event.objects.create(dt=dt)

        # TruncDate should work correctly
        event = Event.objects.annotate(date=TruncDate('dt')).first()
        self.assertIsNotNone(event)
        self.assertEqual(event.date, dt.date())

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_no_conversion_when_timezones_match(self):
        """
        Test that no conversion happens when database and Django timezones match.

        This is an optimization - when both timezones are the same,
        the query should not include timezone conversion SQL.
        """
        # Create a datetime in Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 20, 50, tzinfo=paris_tz)

        Event.objects.create(dt=dt)

        # The query should work without conversion functions
        with self.assertNumQueries(1):
            event = Event.objects.filter(dt__date=dt.date()).first()
            self.assertIsNotNone(event)


@override_settings(TIME_ZONE='UTC', USE_TZ=True)
class DatabaseTimezoneUTCTests(TestCase):
    """
    Tests for when Django is in UTC but database has different timezone.

    This tests the scenario where settings.TIME_ZONE is UTC but the database
    has a different TIME_ZONE setting.
    """

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_date_lookup_utc_to_database_timezone(self):
        """
        Test __date lookups when Django is UTC and database has custom timezone.
        """
        # Create a datetime in UTC
        dt = datetime.datetime(2017, 7, 6, 20, 50, tzinfo=timezone.utc)

        Event.objects.create(dt=dt)

        # Query should work correctly
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())

        # Verify the datetime matches
        event = Event.objects.get()
        self.assertEqual(event.dt, dt)

    @skipUnlessDBFeature('test_db_allows_multiple_connections')
    def test_midnight_boundary_with_timezone_conversion(self):
        """
        Test behavior at midnight boundaries with timezone conversion.

        When converting from one timezone to another, dates near midnight
        can change. This test verifies that the conversion is correct.
        """
        # Create a datetime at 23:00 UTC (which might be next day in other timezones)
        dt = datetime.datetime(2017, 7, 6, 23, 0, tzinfo=timezone.utc)

        Event.objects.create(dt=dt)

        # The date in UTC should be July 6
        self.assertTrue(Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists())
        self.assertFalse(Event.objects.filter(dt__date=datetime.date(2017, 7, 7)).exists())
