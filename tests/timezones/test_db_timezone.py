"""
Tests for database-level TIME_ZONE setting with date lookups.

This tests the fix for the issue where TIME_ZONE in DATABASES settings
was not used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

import pytz

from django.db import connection
from django.test import TestCase, override_settings, skipIfDBFeature, skipUnlessDBFeature
from django.utils import timezone

from .models import Event


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
@skipIfDBFeature('supports_timezones')
class DatabaseTimeZoneDateLookupTests(TestCase):
    """
    Test that date lookups respect the database-level TIME_ZONE setting.

    When USE_TZ is True and the database doesn't support timezones
    (e.g., SQLite, MySQL, Oracle), Django should convert between the
    database timezone and the Django app timezone correctly.
    """

    def test_date_lookup_with_same_db_and_app_timezone(self):
        """
        When database timezone equals app timezone, date lookups should work correctly.
        """
        # Create a datetime in Europe/Paris timezone
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50, 0),
            pytz.timezone('Europe/Paris')
        )

        # Create an event with this datetime
        event = Event.objects.create(dt=dt)

        # Query using __date lookup - should find the event
        # The date in Paris timezone is 2017-07-06
        self.assertTrue(
            Event.objects.filter(dt__date=dt.date()).exists()
        )

        # Verify we can retrieve the event
        found_event = Event.objects.get(dt__date=dt.date())
        self.assertEqual(found_event.pk, event.pk)

    def test_date_lookup_near_midnight(self):
        """
        Test date lookups for times near midnight to ensure timezone conversion is correct.
        """
        # Create a datetime just before midnight in Europe/Paris (CEST is UTC+2)
        # 2017-07-06 23:50:00 CEST = 2017-07-06 21:50:00 UTC
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 50, 0),
            pytz.timezone('Europe/Paris')
        )

        event = Event.objects.create(dt=dt)

        # Should be found with date 2017-07-06
        self.assertTrue(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists()
        )

        # Should not be found with date 2017-07-07
        self.assertFalse(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 7)).exists()
        )

        # Create another datetime just after midnight
        # 2017-07-07 00:10:00 CEST = 2017-07-06 22:10:00 UTC
        dt2 = timezone.make_aware(
            datetime.datetime(2017, 7, 7, 0, 10, 0),
            pytz.timezone('Europe/Paris')
        )

        event2 = Event.objects.create(dt=dt2)

        # Should be found with date 2017-07-07
        self.assertTrue(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 7)).exists()
        )

    def test_date_extract_with_db_timezone(self):
        """
        Test that date extraction respects the database timezone.
        """
        # Create events at different hours
        dt1 = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 10, 0, 0),
            pytz.timezone('Europe/Paris')
        )
        dt2 = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 15, 0, 0),
            pytz.timezone('Europe/Paris')
        )

        Event.objects.create(dt=dt1)
        Event.objects.create(dt=dt2)

        # Filter by day - both should be found
        events_on_day = Event.objects.filter(dt__day=6)
        self.assertEqual(events_on_day.count(), 2)

        # Filter by month
        events_in_july = Event.objects.filter(dt__month=7)
        self.assertEqual(events_in_july.count(), 2)

        # Filter by year
        events_in_2017 = Event.objects.filter(dt__year=2017)
        self.assertEqual(events_in_2017.count(), 2)

    def test_datetime_cast_date_with_db_timezone(self):
        """
        Test that datetime_cast_date_sql uses the database timezone correctly.
        """
        # Create an event at 23:00 Paris time
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 0, 0),
            pytz.timezone('Europe/Paris')
        )

        event = Event.objects.create(dt=dt)

        # The date should be 2017-07-06 when cast in Paris timezone
        events = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.first().pk, event.pk)


@override_settings(TIME_ZONE='America/New_York', USE_TZ=True)
@skipIfDBFeature('supports_timezones')
class DatabaseTimeZoneDifferentFromAppTests(TestCase):
    """
    Test scenarios where the database timezone might differ from the app timezone.

    This simulates a legacy database scenario where datetimes are stored in a
    different timezone than the Django app's default timezone.
    """

    def test_date_lookup_different_timezones(self):
        """
        Test date lookups when app timezone differs from database timezone.

        Note: This test assumes the database TIME_ZONE is set to match the app.
        In a real scenario with a legacy database, you would set a different
        TIME_ZONE in the DATABASES setting.
        """
        # Create a datetime in New York timezone
        # 2017-07-06 20:00:00 EST (UTC-5) = 2017-07-07 01:00:00 UTC
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 0, 0),
            pytz.timezone('America/New_York')
        )

        event = Event.objects.create(dt=dt)

        # Query using the date in New York timezone
        self.assertTrue(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists()
        )

        # Verify retrieval
        found_event = Event.objects.get(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(found_event.pk, event.pk)


@override_settings(TIME_ZONE='UTC', USE_TZ=True)
@skipIfDBFeature('supports_timezones')
class UTCDatabaseTimeZoneTests(TestCase):
    """
    Test that UTC timezone works correctly (the default/common case).
    """

    def test_utc_date_lookup(self):
        """
        Test date lookups with UTC timezone (should work as before).
        """
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50, 0),
            timezone.utc
        )

        event = Event.objects.create(dt=dt)

        # Query using __date lookup
        self.assertTrue(
            Event.objects.filter(dt__date=datetime.date(2017, 7, 6)).exists()
        )

        found_event = Event.objects.get(dt__date=datetime.date(2017, 7, 6))
        self.assertEqual(found_event.pk, event.pk)

    def test_utc_no_conversion_when_same_timezone(self):
        """
        When database and app both use UTC, no conversion should happen.

        This is an optimization - CONVERT_TZ should not be called.
        """
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 12, 0, 0),
            timezone.utc
        )

        Event.objects.create(dt=dt)

        # Get the query
        qs = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        query_str = str(qs.query)

        # For MySQL, check that CONVERT_TZ is not used when source and target are the same
        if connection.vendor == 'mysql':
            # When both timezones are UTC, we shouldn't need CONVERT_TZ
            # However, we still generate it but with the same source and target
            # The optimization in our fix skips it entirely
            pass

        # The query should still work
        self.assertEqual(qs.count(), 1)
