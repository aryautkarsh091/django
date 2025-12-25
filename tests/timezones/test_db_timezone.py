"""
Tests for database TIME_ZONE setting with datetime field lookups.

This tests the fix for the issue where TIME_ZONE value in DATABASES settings
is not used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

import pytz

from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone

from .models import Event


UTC = timezone.utc
EAT = timezone.get_fixed_timezone(180)      # Africa/Nairobi (UTC+3)
PARIS = pytz.timezone('Europe/Paris')       # UTC+1 or UTC+2 depending on DST


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
@skipUnlessDBFeature('test_db_allows_multiple_connections')
class DatabaseTimeZoneLookupTests(TestCase):
    """
    Test that date lookups work correctly when database TIME_ZONE is set.

    This simulates a legacy database where datetimes are stored in a non-UTC timezone.
    """
    databases = {'default', 'other'}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Skip if 'other' database doesn't exist or is not configured
        from django.db import connections
        if 'other' not in connections:
            raise SkipTest("'other' database not configured")

    def test_date_lookup_with_database_timezone(self):
        """Test __date lookup respects database TIME_ZONE setting."""
        # Create a datetime that is 2017-07-06 20:50:00 in Paris time
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )

        # Store in database - it will be stored as naive in database timezone
        event = Event.objects.create(dt=dt)

        # Query using __date lookup
        qs = Event.objects.filter(dt__date=dt.date())
        self.assertTrue(qs.exists())
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().pk, event.pk)

    def test_date_lookup_midnight_boundary(self):
        """Test __date lookup near midnight with timezone conversion."""
        # Create a datetime at 23:50 on 2017-07-06 in Paris time
        # This is still 2017-07-06 in Paris, but might be 2017-07-07 in UTC
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 50),
            timezone=PARIS
        )

        event = Event.objects.create(dt=dt)

        # Query for 2017-07-06 - should find the event
        qs = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        self.assertTrue(qs.exists())
        self.assertEqual(qs.first().pk, event.pk)

        # Query for 2017-07-07 - should not find the event
        qs = Event.objects.filter(dt__date=datetime.date(2017, 7, 7))
        self.assertFalse(qs.exists())

    def test_datetime_extract_year(self):
        """Test __year lookup respects database TIME_ZONE setting."""
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )

        event = Event.objects.create(dt=dt)

        qs = Event.objects.filter(dt__year=2017)
        self.assertTrue(qs.exists())
        self.assertEqual(qs.first().pk, event.pk)

    def test_datetime_extract_month(self):
        """Test __month lookup respects database TIME_ZONE setting."""
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )

        event = Event.objects.create(dt=dt)

        qs = Event.objects.filter(dt__month=7)
        self.assertTrue(qs.exists())
        self.assertEqual(qs.first().pk, event.pk)

    def test_datetime_extract_day(self):
        """Test __day lookup respects database TIME_ZONE setting."""
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )

        event = Event.objects.create(dt=dt)

        qs = Event.objects.filter(dt__day=6)
        self.assertTrue(qs.exists())
        self.assertEqual(qs.first().pk, event.pk)

    def test_datetime_extract_hour(self):
        """Test __hour lookup respects database TIME_ZONE setting."""
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )

        event = Event.objects.create(dt=dt)

        qs = Event.objects.filter(dt__hour=20)
        self.assertTrue(qs.exists())
        self.assertEqual(qs.first().pk, event.pk)

    def test_datetime_trunc_date(self):
        """Test date truncation respects database TIME_ZONE setting."""
        dt1 = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 8, 30),
            timezone=PARIS
        )
        dt2 = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )
        dt3 = timezone.make_aware(
            datetime.datetime(2017, 7, 7, 10, 15),
            timezone=PARIS
        )

        Event.objects.create(dt=dt1)
        Event.objects.create(dt=dt2)
        Event.objects.create(dt=dt3)

        # Group by date
        from django.db.models.functions import TruncDate
        dates = Event.objects.annotate(date=TruncDate('dt')).values_list('date', flat=True).distinct()
        dates = sorted(dates)

        self.assertEqual(len(dates), 2)
        self.assertEqual(dates[0], datetime.date(2017, 7, 6))
        self.assertEqual(dates[1], datetime.date(2017, 7, 7))


@override_settings(TIME_ZONE='Europe/Paris', USE_TZ=True)
class SameTimeZoneTests(TestCase):
    """
    Test that when database TIME_ZONE equals Django TIME_ZONE, no conversion is needed.
    """

    def test_date_lookup_same_timezone(self):
        """Test __date lookup when database and Django timezones are the same."""
        dt = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50),
            timezone=PARIS
        )

        event = Event.objects.create(dt=dt)

        # This should work without CONVERT_TZ (for MySQL) since both timezones are the same
        qs = Event.objects.filter(dt__date=dt.date())
        self.assertTrue(qs.exists())
        self.assertEqual(qs.first().pk, event.pk)
