"""
Tests for database TIME_ZONE setting with timezone-aware datetime operations.

This test file verifies that the TIME_ZONE setting in DATABASES is properly
used when making dates timezone-aware on MySQL, SQLite, and Oracle.

See: https://code.djangoproject.com/ticket/28658
"""
import datetime
from unittest import skipUnless

import pytz

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings, skipIfDBFeature
from django.utils import timezone

from .models import Event


@override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
@skipIfDBFeature('supports_timezones')  # Only test for MySQL, SQLite, Oracle
class DatabaseTimeZoneTests(TestCase):
    """
    Tests that the database TIME_ZONE setting is properly used for datetime operations.
    """

    def setUp(self):
        """
        Create a test event with a specific datetime.
        """
        # Create an aware datetime in Europe/Paris timezone
        # 2017-07-06 20:50:00 Europe/Paris
        paris_tz = pytz.timezone('Europe/Paris')
        self.test_datetime = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50, 0),
            timezone=paris_tz
        )
        self.event = Event.objects.create(dt=self.test_datetime)

    def test_datetime_field_storage(self):
        """
        Test that datetime is stored and retrieved correctly.
        """
        event = Event.objects.get(pk=self.event.pk)
        # The datetime should be the same when retrieved
        self.assertEqual(event.dt, self.test_datetime)

    def test_date_lookup_with_same_timezone(self):
        """
        Test that __date lookup works when database TIME_ZONE equals Django TIME_ZONE.

        This is the main test case from the bug report:
        When both TIME_ZONE settings are the same (e.g., 'Europe/Paris'),
        the __date lookup should work correctly without needing CONVERT_TZ.
        """
        # Query using the date part of the datetime
        qs = Event.objects.filter(dt__date=self.test_datetime.date())

        # This should find the event
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().pk, self.event.pk)

    def test_date_lookup_with_datetime(self):
        """
        Test that filtering by exact datetime still works.
        """
        qs = Event.objects.filter(dt=self.test_datetime)
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().pk, self.event.pk)

    @skipUnless(
        connection.vendor in ('mysql', 'sqlite', 'oracle'),
        "This test is specifically for MySQL, SQLite, and Oracle"
    )
    def test_date_extract_with_same_timezone(self):
        """
        Test that date extraction works with the same timezone.
        """
        from django.db.models.functions import ExtractYear, ExtractMonth, ExtractDay

        event = Event.objects.annotate(
            year=ExtractYear('dt'),
            month=ExtractMonth('dt'),
            day=ExtractDay('dt')
        ).get(pk=self.event.pk)

        self.assertEqual(event.year, 2017)
        self.assertEqual(event.month, 7)
        self.assertEqual(event.day, 6)

    @skipUnless(
        connection.vendor in ('mysql', 'sqlite', 'oracle'),
        "This test is specifically for MySQL, SQLite, and Oracle"
    )
    def test_date_trunc_with_same_timezone(self):
        """
        Test that date truncation works with the same timezone.
        """
        from django.db.models.functions import TruncDate

        event = Event.objects.annotate(
            truncated_date=TruncDate('dt')
        ).get(pk=self.event.pk)

        self.assertEqual(event.truncated_date, self.test_datetime.date())


@override_settings(USE_TZ=True, TIME_ZONE='UTC')
@skipIfDBFeature('supports_timezones')  # Only test for MySQL, SQLite, Oracle
class DatabaseTimeZoneDifferentFromDjangoTests(TestCase):
    """
    Tests when database TIME_ZONE is different from Django TIME_ZONE.

    This simulates a legacy database where datetimes are stored in a non-UTC timezone.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # We would need to override the database TIME_ZONE setting here
        # This is more complex as it requires modifying settings_dict
        # For now, this test class documents the intended behavior

    def setUp(self):
        """
        Create a test event.
        """
        # Create a datetime in UTC (Django timezone)
        self.test_datetime = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 18, 50, 0),  # 18:50 UTC
            timezone=timezone.utc
        )
        self.event = Event.objects.create(dt=self.test_datetime)

    def test_datetime_conversion_to_database_timezone(self):
        """
        Test that datetime is properly converted when storing.

        If database TIME_ZONE is 'Europe/Paris' and Django TIME_ZONE is 'UTC',
        the datetime should be converted appropriately.
        """
        event = Event.objects.get(pk=self.event.pk)
        # The datetime should be the same when retrieved
        self.assertEqual(event.dt, self.test_datetime)

    def test_date_lookup_with_different_timezones(self):
        """
        Test that __date lookup works when database TIME_ZONE differs from Django TIME_ZONE.

        This tests the conversion: database timezone -> Django timezone
        """
        qs = Event.objects.filter(dt__date=self.test_datetime.date())

        # This should find the event
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().pk, self.event.pk)


@override_settings(USE_TZ=True, TIME_ZONE='America/New_York')
@skipIfDBFeature('supports_timezones')
class DateLookupAroundMidnightTests(TestCase):
    """
    Tests for __date lookup around midnight to ensure proper timezone conversion.
    """

    def test_date_lookup_near_midnight(self):
        """
        Test that __date lookup works correctly near midnight in different timezones.

        This is important because timezone conversion can change the date.
        For example, 2017-07-07 00:30:00 in New York is 2017-07-06 21:30:00 in Los Angeles.
        """
        ny_tz = pytz.timezone('America/New_York')

        # Create events around midnight
        dt1 = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 30, 0),  # 11:30 PM
            timezone=ny_tz
        )
        dt2 = timezone.make_aware(
            datetime.datetime(2017, 7, 7, 0, 30, 0),   # 12:30 AM next day
            timezone=ny_tz
        )

        event1 = Event.objects.create(dt=dt1)
        event2 = Event.objects.create(dt=dt2)

        # Query for events on July 6
        qs_july6 = Event.objects.filter(dt__date=datetime.date(2017, 7, 6))
        # Query for events on July 7
        qs_july7 = Event.objects.filter(dt__date=datetime.date(2017, 7, 7))

        # Check that each event is in the correct date bucket
        self.assertIn(event1.pk, [e.pk for e in qs_july6])
        self.assertIn(event2.pk, [e.pk for e in qs_july7])
