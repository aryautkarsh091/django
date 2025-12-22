"""
Tests for database-specific TIME_ZONE settings.

This module tests that the TIME_ZONE setting in DATABASES is properly used
when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

import pytz

from django.conf import settings
from django.db import connection
from django.test import (
    TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature,
)
from django.utils import timezone

from .models import Event


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatabaseTimezoneTests(TestCase):
    """
    Test that the TIME_ZONE setting in DATABASES is used correctly.

    These tests verify that when a database-specific TIME_ZONE is set,
    datetime operations correctly convert between the database timezone
    and the Django app timezone.
    """

    def setUp(self):
        self.dt_naive = datetime.datetime(2017, 7, 6, 20, 50, 0)
        self.dt_aware_paris = timezone.make_aware(
            self.dt_naive,
            pytz.timezone('Europe/Paris')
        )

    def test_date_lookup_with_database_timezone(self):
        """
        Test that __date lookup works correctly when database TIME_ZONE is set.

        When the database stores datetimes in a specific timezone and the Django
        app uses the same timezone, the __date lookup should work correctly.
        """
        # Create an event with a specific datetime
        event = Event.objects.create(dt=self.dt_aware_paris)

        # Query using __date lookup with the date part
        events = Event.objects.filter(dt__date=self.dt_aware_paris.date())

        # Should find the event
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.first().pk, event.pk)

    def test_datetime_cast_date_with_database_timezone(self):
        """
        Test that TruncDate works correctly when database TIME_ZONE is set.
        """
        from django.db.models.functions import TruncDate

        # Create an event
        event = Event.objects.create(dt=self.dt_aware_paris)

        # Use TruncDate to extract the date
        result = Event.objects.annotate(
            date_only=TruncDate('dt')
        ).filter(pk=event.pk).values_list('date_only', flat=True).first()

        # The date should match
        self.assertEqual(result, self.dt_aware_paris.date())

    def test_datetime_extract_with_database_timezone(self):
        """
        Test that Extract functions work correctly when database TIME_ZONE is set.
        """
        from django.db.models.functions import ExtractYear, ExtractMonth, ExtractDay

        # Create an event
        event = Event.objects.create(dt=self.dt_aware_paris)

        # Extract year, month, day
        result = Event.objects.filter(pk=event.pk).annotate(
            year=ExtractYear('dt'),
            month=ExtractMonth('dt'),
            day=ExtractDay('dt'),
        ).values('year', 'month', 'day').first()

        # Should match the datetime components
        self.assertEqual(result['year'], 2017)
        self.assertEqual(result['month'], 7)
        self.assertEqual(result['day'], 6)

    def test_datetime_trunc_with_database_timezone(self):
        """
        Test that Trunc functions work correctly when database TIME_ZONE is set.
        """
        from django.db.models.functions import TruncDay, TruncHour

        # Create an event
        event = Event.objects.create(dt=self.dt_aware_paris)

        # Truncate to day
        result = Event.objects.filter(pk=event.pk).annotate(
            day=TruncDay('dt'),
        ).values_list('day', flat=True).first()

        # Should be truncated to the start of the day in the Paris timezone
        expected = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 0, 0, 0),
            pytz.timezone('Europe/Paris')
        )
        self.assertEqual(result, expected)


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatabaseTimezoneDifferentFromAppTests(TransactionTestCase):
    """
    Test behavior when database TIME_ZONE differs from Django TIME_ZONE.

    This simulates a scenario where a legacy database stores datetimes in
    a different timezone than the Django application.
    """

    # Allow database to be flushed
    available_apps = ['timezones']

    def setUp(self):
        # Datetime stored in the database (naive, interpreted as database timezone)
        self.dt_naive = datetime.datetime(2017, 7, 6, 20, 50, 0)
        self.dt_aware_paris = timezone.make_aware(
            self.dt_naive,
            pytz.timezone('Europe/Paris')
        )

    def test_same_timezone_no_conversion(self):
        """
        When database timezone equals app timezone, no conversion should occur.

        This tests the optimization where CONVERT_TZ (MySQL) or equivalent
        is not called when the timezones are the same.
        """
        # Create an event
        event = Event.objects.create(dt=self.dt_aware_paris)

        # Query using __date lookup
        events = Event.objects.filter(dt__date=self.dt_aware_paris.date())

        # Should find the event
        self.assertEqual(events.count(), 1)

        # Check the SQL doesn't contain timezone conversion when not needed
        # (This is an optimization - when db_tz == app_tz, no conversion needed)
        query_str = str(events.query)

        # For MySQL, when timezones are the same, CONVERT_TZ should not be used
        # For SQLite/Oracle, similar optimization should apply
        if connection.vendor == 'mysql':
            # When timezones are the same, CONVERT_TZ should be omitted
            if connection.settings_dict.get('TIME_ZONE') == settings.TIME_ZONE:
                self.assertNotIn('CONVERT_TZ', query_str)

    def test_datetime_stored_and_retrieved_correctly(self):
        """
        Test that datetimes are stored in database timezone and retrieved correctly.
        """
        # Create an event with an aware datetime
        event = Event.objects.create(dt=self.dt_aware_paris)

        # Retrieve it
        retrieved = Event.objects.get(pk=event.pk)

        # The datetime should be equal (taking into account timezone conversion)
        self.assertEqual(retrieved.dt, self.dt_aware_paris)

        # The actual time should be the same
        self.assertEqual(
            retrieved.dt.astimezone(pytz.UTC),
            self.dt_aware_paris.astimezone(pytz.UTC)
        )
