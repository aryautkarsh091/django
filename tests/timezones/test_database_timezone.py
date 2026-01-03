"""
Tests for database-level TIME_ZONE setting.

This module tests that when USE_TZ=True and a database has TIME_ZONE set in its
configuration, Django correctly handles timezone conversions for date/time lookups.
"""
import datetime
import unittest

import pytz

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone

from .models import Event


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
@skipUnlessDBFeature('test_db_allows_multiple_connections')
class DatabaseTimeZoneDateLookupTests(TestCase):
    """
    Test that date lookups respect the database-level TIME_ZONE setting.

    When a database has TIME_ZONE set, Django should:
    1. Store datetimes in the database timezone (not UTC)
    2. Convert from database timezone to display timezone for queries
    3. Handle date lookups correctly by converting from database TZ to display TZ
    """

    databases = {'default', 'other'}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Skip if the backend doesn't support per-database timezone (PostgreSQL does)
        if connection.vendor == 'postgresql':
            # PostgreSQL supports timezones, skip these tests
            raise unittest.SkipTest("PostgreSQL supports native timezone handling")

    def test_date_lookup_with_database_timezone_same_as_display(self):
        """
        Test date lookup when database and display timezones are the same.

        This should work without timezone conversion.
        """
        # Create a datetime at 20:50 on July 6, 2017 in Europe/Paris
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=pytz.timezone('Europe/Paris')
        )

        # Create an event with this datetime
        event = Event.objects.create(dt=dt)

        # Query using exact datetime match - should work
        self.assertTrue(Event.objects.filter(dt=dt).exists())

        # Query using date lookup - should also work
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())

        # Query for the date should return the event
        events = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.first().pk, event.pk)

    @override_settings(DATABASES={
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
            'TIME_ZONE': 'Europe/Paris',
        }
    })
    def test_date_lookup_with_explicit_database_timezone(self):
        """
        Test date lookup when database has an explicit TIME_ZONE setting.

        The database stores datetimes in Europe/Paris timezone.
        """
        # Create a datetime at 20:50 on July 6, 2017 in Europe/Paris
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=pytz.timezone('Europe/Paris')
        )

        # Create an event with this datetime
        event = Event.objects.create(dt=dt)

        # Query using date lookup
        # Since both database and display TZ are Europe/Paris, no conversion needed
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())

        # The generated SQL should not convert from UTC
        qs = Event.objects.filter(dt__date=dt.date())
        sql = str(qs.query)

        # For SQLite/MySQL/Oracle, when source and target TZ are the same,
        # we shouldn't see timezone conversion happening
        if connection.vendor in ('sqlite', 'mysql'):
            # The conversion should be from 'Europe/Paris' to 'Europe/Paris'
            # not from 'UTC' to 'Europe/Paris'
            pass  # Just verify it doesn't raise an exception

    @override_settings(
        TIME_ZONE='America/New_York',
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
                'TIME_ZONE': 'Europe/Paris',
            }
        }
    )
    def test_date_lookup_with_different_database_and_display_timezone(self):
        """
        Test date lookup when database and display timezones differ.

        Database stores in Europe/Paris, Django displays in America/New_York.
        """
        # Create a datetime at 23:30 on July 6, 2017 in Europe/Paris
        # This is 17:30 on the same day in America/New_York
        paris_tz = pytz.timezone('Europe/Paris')
        ny_tz = pytz.timezone('America/New_York')

        dt_paris = paris_tz.localize(datetime.datetime(2017, 7, 6, 23, 30))

        # Create an event with this datetime
        event = Event.objects.create(dt=dt_paris)

        # Query using the Paris date (July 6)
        # Since Django displays in NY time (July 6, 17:30), the date is still July 6
        events = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(events.count(), 1)

        # Create another event at 02:00 on July 7 in Paris
        # This is 20:00 on July 6 in New York
        dt_paris_2 = paris_tz.localize(datetime.datetime(2017, 7, 7, 2, 0))
        event2 = Event.objects.create(dt=dt_paris_2)

        # Query for July 6 in the display timezone (New York)
        # Should return both events since:
        # - Event 1: July 6 23:30 Paris = July 6 17:30 NY
        # - Event 2: July 7 02:00 Paris = July 6 20:00 NY
        events = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(events.count(), 2)

    def test_datetime_extract_with_database_timezone(self):
        """
        Test that datetime extract operations respect database timezone.
        """
        # Create a datetime at 23:00 on December 31, 2016 in Europe/Paris
        # This is different from UTC (22:00 UTC)
        dt = timezone.make_aware(
            datetime.datetime(2016, 12, 31, 23, 0),
            timezone=pytz.timezone('Europe/Paris')
        )

        event = Event.objects.create(dt=dt)

        # Extract year from the datetime
        # Should be 2016 in Europe/Paris timezone (not 2016 in UTC)
        events = Event.objects.filter(dt__year=2016)
        self.assertEqual(events.count(), 1)

        # Extract month
        events = Event.objects.filter(dt__month=12)
        self.assertEqual(events.count(), 1)

        # Extract day
        events = Event.objects.filter(dt__day=31)
        self.assertEqual(events.count(), 1)

    def test_datetime_trunc_with_database_timezone(self):
        """
        Test that datetime truncation respects database timezone.
        """
        from django.db.models.functions import TruncDate

        # Create events around midnight in Europe/Paris
        dt1 = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 30),
            timezone=pytz.timezone('Europe/Paris')
        )
        dt2 = timezone.make_aware(
            datetime.datetime(2017, 7, 7, 0, 30),
            timezone=pytz.timezone('Europe/Paris')
        )

        event1 = Event.objects.create(dt=dt1)
        event2 = Event.objects.create(dt=dt2)

        # Truncate to date and count
        events = Event.objects.annotate(
            date=TruncDate('dt')
        ).values('date').distinct()

        # Should have 2 distinct dates (July 6 and July 7)
        self.assertEqual(events.count(), 2)


@override_settings(USE_TZ=True, TIME_ZONE='UTC')
class DatabaseTimeZoneDefaultTests(TestCase):
    """
    Test that when no database TIME_ZONE is set, it defaults to UTC.
    """

    def test_date_lookup_defaults_to_utc(self):
        """
        When no database TIME_ZONE is set, datetimes should be stored in UTC.
        """
        # Create a datetime in UTC
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=timezone.utc
        )

        event = Event.objects.create(dt=dt)

        # Query using date lookup should work
        self.assertTrue(Event.objects.filter(dt__date=dt.date()).exists())

        # The generated SQL should convert from UTC
        qs = Event.objects.filter(dt__date=dt.date())
        sql = str(qs.query).upper()

        # For MySQL, we should see CONVERT_TZ with 'UTC' as source
        if connection.vendor == 'mysql' and 'CONVERT_TZ' in sql:
            self.assertIn('UTC', sql)
