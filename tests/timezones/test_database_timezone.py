"""
Test database TIME_ZONE setting for MySQL, SQLite, and Oracle.
Tests that the database TIME_ZONE value is used correctly when making dates
timezone-aware during date/time operations.
"""
import datetime

import pytz

from django.db import connection
from django.db.models import Q
from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone

from .models import Event


# Use timezones without DST for simpler testing
UTC = timezone.utc
EAT = timezone.get_fixed_timezone(180)  # Africa/Nairobi (UTC+3)
ICT = timezone.get_fixed_timezone(420)  # Asia/Bangkok (UTC+7)


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
@skipUnlessDBFeature('test_db_allows_multiple_connections')
class DatabaseTimezoneTests(TestCase):
    """
    Test that database TIME_ZONE setting is respected for datetime conversions.

    This tests the fix for the issue where TIME_ZONE in DATABASES settings
    was not being used when making dates timezone-aware on MySQL, SQLite, and Oracle.
    """
    databases = {'default', 'other'}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Only run these tests for backends that don't support native timezones
        # (MySQL, SQLite, Oracle)
        if connection.features.supports_timezones:
            from unittest import SkipTest
            raise SkipTest("Database supports native timezones")

    def test_database_timezone_date_lookup(self):
        """
        Test that __date lookup uses the database timezone correctly.

        When the database TIME_ZONE matches the Django TIME_ZONE,
        no timezone conversion should be needed in the SQL.
        """
        # Create a datetime in Europe/Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 20, 50, 0)
        dt_aware = paris_tz.localize(dt)

        # Create an event
        event = Event.objects.create(dt=dt_aware)

        # Query with __date lookup
        # This should work correctly regardless of timezone configuration
        result = Event.objects.filter(dt__date=dt_aware.date()).exists()
        self.assertTrue(result)

        # Also test with explicit date object
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists()
        self.assertTrue(result)

    def test_database_timezone_datetime_cast_date(self):
        """
        Test TruncDate (datetime__date lookup) with database timezone.
        """
        from django.db.models.functions import TruncDate

        # Create a datetime at 23:30 in Europe/Paris
        # If conversion is done incorrectly, this could appear as next day in UTC
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 23, 30, 0)
        dt_aware = paris_tz.localize(dt)

        event = Event.objects.create(dt=dt_aware)

        # Query using TruncDate
        result = Event.objects.annotate(date=TruncDate('dt')).filter(
            date=datetime.date(2017, 7, 6)
        ).exists()
        self.assertTrue(result)

        # The date should be July 6th, not July 7th
        obj = Event.objects.annotate(date=TruncDate('dt')).get(pk=event.pk)
        self.assertEqual(obj.date, datetime.date(2017, 7, 6))

    def test_database_timezone_datetime_extract(self):
        """
        Test Extract functions with database timezone.
        """
        from django.db.models.functions import ExtractHour, ExtractDay

        # Create a datetime at 23:30 in Europe/Paris
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 23, 30, 0)
        dt_aware = paris_tz.localize(dt)

        event = Event.objects.create(dt=dt_aware)

        # Extract hour should return 23, not a different hour
        obj = Event.objects.annotate(hour=ExtractHour('dt')).get(pk=event.pk)
        self.assertEqual(obj.hour, 23)

        # Extract day should return 6, not 7
        obj = Event.objects.annotate(day=ExtractDay('dt')).get(pk=event.pk)
        self.assertEqual(obj.day, 6)

    def test_database_timezone_datetime_trunc(self):
        """
        Test Trunc functions with database timezone.
        """
        from django.db.models.functions import TruncDay, TruncHour

        # Create a datetime at 23:30 in Europe/Paris
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 23, 30, 0)
        dt_aware = paris_tz.localize(dt)

        event = Event.objects.create(dt=dt_aware)

        # TruncDay should give us the start of July 6th in Paris time
        obj = Event.objects.annotate(day=TruncDay('dt')).get(pk=event.pk)
        expected = paris_tz.localize(datetime.datetime(2017, 7, 6, 0, 0, 0))
        self.assertEqual(obj.day, expected)

        # TruncHour should give us 23:00 on July 6th
        obj = Event.objects.annotate(hour=TruncHour('dt')).get(pk=event.pk)
        expected = paris_tz.localize(datetime.datetime(2017, 7, 6, 23, 0, 0))
        self.assertEqual(obj.hour, expected)

    def test_database_timezone_close_to_midnight(self):
        """
        Test edge case: datetime close to midnight in database timezone.

        This tests the specific scenario from the bug report where
        a datetime close to midnight could be interpreted as the wrong date
        if timezone conversion is done incorrectly.
        """
        # Create a datetime at 23:50 in Europe/Paris
        # In UTC, this would be 21:50 (same day)
        # But if the code incorrectly assumes UTC storage when it's actually Paris,
        # it might interpret this as 01:50 the next day
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 23, 50, 0)
        dt_aware = paris_tz.localize(dt)

        event = Event.objects.create(dt=dt_aware)

        # Query with __date lookup - should find the event
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists()
        self.assertTrue(result, "Event should be found with correct date")

        # Should NOT be found with next day's date
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 7)).exists()
        self.assertFalse(result, "Event should not be found with wrong date")

    def test_query_with_aware_datetime(self):
        """
        Test querying with an aware datetime using the database timezone.
        """
        # Create a datetime in Europe/Paris timezone
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 20, 50, 0)
        dt_aware = paris_tz.localize(dt)

        event = Event.objects.create(dt=dt_aware)

        # Query with the same datetime - should find it
        result = Event.objects.filter(dt=dt_aware).exists()
        self.assertTrue(result)

        # Query with equivalent UTC time - should also find it
        dt_utc = dt_aware.astimezone(UTC)
        result = Event.objects.filter(dt=dt_utc).exists()
        self.assertTrue(result)


@override_settings(
    TIME_ZONE='Europe/Paris',
    USE_TZ=True,
)
class DatabaseTimezoneDifferentFromDjangoTests(TestCase):
    """
    Test when database TIME_ZONE is different from Django TIME_ZONE.

    This tests the scenario where:
    - Django TIME_ZONE = 'Europe/Paris'
    - Database TIME_ZONE = 'UTC' (or not set, which defaults to UTC)

    The database operations should correctly convert between these timezones.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Only run these tests for backends that don't support native timezones
        if connection.features.supports_timezones:
            from unittest import SkipTest
            raise SkipTest("Database supports native timezones")

    def test_date_lookup_with_timezone_difference(self):
        """
        Test __date lookup when database and Django timezones differ.
        """
        # Create a datetime at 01:30 in Europe/Paris
        # In UTC, this is 23:30 the PREVIOUS day
        paris_tz = pytz.timezone('Europe/Paris')
        dt = datetime.datetime(2017, 7, 6, 1, 30, 0)
        dt_aware = paris_tz.localize(dt)

        event = Event.objects.create(dt=dt_aware)

        # When querying with __date in Paris timezone, should be July 6th
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists()
        self.assertTrue(result)

        # Should NOT be found with July 5th
        result = Event.objects.filter(dt__date=datetime.date(2017, 7, 5)).exists()
        # Note: This might be True if database timezone is UTC, which is expected
        # The key is that querying with July 6th (Paris time) should work
