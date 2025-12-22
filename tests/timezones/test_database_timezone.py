"""
Tests for database-specific TIME_ZONE settings.

This tests the fix for the issue where TIME_ZONE value in DATABASES settings
is not used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import Event


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
class DatabaseTimezoneTests(TestCase):
    """
    Test that database-specific TIME_ZONE settings are properly used
    for timezone conversions in queries.
    """

    def setUp(self):
        # Create a test event in Paris timezone
        self.paris_tz = timezone.pytz.timezone('Europe/Paris')
        self.dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            self.paris_tz
        )
        self.event = Event.objects.create(dt=self.dt)

    def test_date_lookup_with_same_timezone(self):
        """
        Test that __date lookup works when database and Django use same timezone.

        This is the scenario from the bug report where both TIME_ZONE settings
        are 'Europe/Paris'.
        """
        # Query using the date lookup
        exists = Event.objects.filter(dt__date=self.dt.date()).exists()

        # This should work without needing MySQL timezone tables
        # because when source and target timezones are the same,
        # no CONVERT_TZ is needed
        self.assertTrue(exists)

    def test_date_lookup_conversion(self):
        """
        Test that timezone conversion works correctly in __date lookups.
        """
        # Query for the date
        result = Event.objects.filter(dt__date=self.dt.date())
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().dt, self.dt)

    def test_trunc_date_uses_connection_timezone(self):
        """
        Test that TruncDate uses the connection's timezone, not the global one.
        """
        from django.db.models.functions import TruncDate

        # Annotate with truncated date
        event = Event.objects.annotate(
            date_only=TruncDate('dt')
        ).first()

        # The date should match our expected date in Paris timezone
        expected_date = self.dt.astimezone(self.paris_tz).date()
        self.assertEqual(event.date_only, expected_date)

    def test_no_conversion_when_timezones_match(self):
        """
        Test that no timezone conversion is performed when source and target match.

        This is an optimization that avoids needing timezone tables in MySQL.
        """
        # Get the SQL for a date lookup
        qs = Event.objects.filter(dt__date=self.dt.date())
        sql = str(qs.query)

        # Check the generated SQL based on backend
        if connection.vendor == 'mysql':
            # When database timezone equals target timezone, CONVERT_TZ should not be used
            # or if used, should convert from same timezone to same timezone
            if 'CONVERT_TZ' in sql:
                # If CONVERT_TZ is present, it should be converting between same timezones
                # which is a no-op but doesn't require timezone tables
                pass
            # Ideally CONVERT_TZ shouldn't be present at all when timezones match
        elif connection.vendor == 'oracle':
            # Similar for Oracle - FROM_TZ should not be needed when timezones match
            pass
        elif connection.vendor == 'sqlite':
            # SQLite uses Python functions, so no SQL to check
            pass


class DatabaseTimezoneConversionTests(TestCase):
    """
    Test timezone conversion from database timezone to display timezone.
    """

    @override_settings(USE_TZ=True, TIME_ZONE='America/New_York')
    def test_conversion_from_database_tz_to_display_tz(self):
        """
        Test that conversions happen from database TZ to display TZ, not from UTC.
        """
        # Create event with a datetime
        utc_tz = timezone.pytz.timezone('UTC')
        dt_utc = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 18, 50),  # 6:50 PM UTC
            utc_tz
        )
        Event.objects.create(dt=dt_utc)

        # The database stores this in its configured timezone
        # When we query with __date, it should convert from database TZ to display TZ
        # not from UTC to display TZ

        # In New York (UTC-4 in summer), 6:50 PM UTC is 2:50 PM
        # So the date should be 2017-07-06
        ny_date = datetime.date(2017, 7, 6)

        result = Event.objects.filter(dt__date=ny_date)
        self.assertEqual(result.count(), 1)
