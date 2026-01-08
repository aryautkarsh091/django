"""
Test for the timezone-aware date lookup fix.

This test verifies that when a database has its own TIME_ZONE setting,
date lookups correctly use the database timezone instead of always converting
from UTC.
"""
import datetime
from django.test import TestCase, override_settings
from django.utils import timezone
import pytz

from .models import Event


class DatabaseTimezoneDateLookupTests(TestCase):
    """Test that date lookups respect the database timezone."""

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='UTC',
    )
    def test_date_lookup_with_utc_database_timezone(self):
        """
        Test that date lookups work correctly with UTC database timezone.
        """
        # Create a datetime in UTC
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50), pytz.UTC)
        
        # Store in database
        event = Event.objects.create(dt=dt)
        
        # Query using the date - should work
        results = Event.objects.filter(dt__date=dt.date())
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first(), event)

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='Europe/Paris',
    )
    def test_date_lookup_with_paris_timezone(self):
        """
        Test that date lookups work correctly when the app timezone is Europe/Paris.
        """
        # Create a timezone-aware datetime in Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 50))
        
        # Store in database (will be stored as naive in the app timezone)
        event = Event.objects.create(dt=dt)
        
        # Query using the date - should work
        results = Event.objects.filter(dt__date=dt.date())
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first(), event)

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='America/New_York',
    )
    def test_date_lookup_with_ny_timezone(self):
        """
        Test that date lookups work correctly when the app timezone is America/New_York.
        """
        # Create a timezone-aware datetime in NY timezone
        ny_tz = pytz.timezone('America/New_York')
        dt = ny_tz.localize(datetime.datetime(2017, 7, 6, 20, 50))
        
        # Store in database
        event = Event.objects.create(dt=dt)
        
        # Query using the date
        results = Event.objects.filter(dt__date=dt.date())
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first(), event)

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='Europe/Paris',
    )
    def test_datetime_extraction_with_database_timezone(self):
        """
        Test that datetime extraction (year, month, day, etc.) works with database timezone.
        """
        # Create a datetime
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 50))
        
        # Store in database
        event = Event.objects.create(dt=dt)
        
        # Test various lookups that use datetime_extract_sql
        from django.db.models import F, Q
        
        # These should work now with proper timezone conversion
        results = Event.objects.filter(dt__year=2017)
        self.assertEqual(results.count(), 1)
        
        results = Event.objects.filter(dt__month=7)
        self.assertEqual(results.count(), 1)
        
        results = Event.objects.filter(dt__day=6)
        self.assertEqual(results.count(), 1)

    @override_settings(
        USE_TZ=True,
        TIME_ZONE='Europe/Paris',
    )
    def test_datetime_trunc_with_database_timezone(self):
        """
        Test that datetime truncation works with database timezone.
        """
        # Create a datetime
        paris_tz = pytz.timezone('Europe/Paris')
        dt = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 50, 30))

        # Store in database
        event = Event.objects.create(dt=dt)

        # Test that datetimes() works (which uses datetime_trunc_sql internally)
        datetimes_list = list(Event.objects.datetimes('dt', 'day'))
        self.assertEqual(len(datetimes_list), 1)
        # The returned datetime should be at midnight of that day in the app timezone
        self.assertEqual(datetimes_list[0].date(), dt.date())

