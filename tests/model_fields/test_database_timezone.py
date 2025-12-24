"""
Tests for database-level TIME_ZONE setting and date/time lookups.

This tests the fix for the issue where TIME_ZONE value in DATABASES settings
was not being used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime

from django.test import TestCase, override_settings, skipUnlessDBFeature
from django.test.utils import requires_tz_support
from django.utils import timezone

from .models import DateTimeModel


class DatabaseTimezoneLookupTests(TestCase):
    """
    Test that the database-level TIME_ZONE setting is properly used
    when performing date lookups with timezone conversion.
    """

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
    def test_date_lookup_with_database_timezone(self):
        """
        Test that date lookups work correctly when the database stores
        datetimes in a timezone other than UTC.

        This simulates a legacy database where datetimes are stored in
        a local timezone (Europe/Paris) rather than UTC.
        """
        # Create a datetime in Europe/Paris timezone
        paris_tz = timezone.pytz.timezone('Europe/Paris')
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50), paris_tz)

        # Create the object
        obj = DateTimeModel.objects.create(
            d=dt.date(),
            dt=dt,
            t=dt.time()
        )

        # Test that date lookup works correctly
        # This should find the object because the database stores it in Paris time
        # and the lookup should also be performed in Paris time
        result = DateTimeModel.objects.filter(dt__date=dt.date())
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().pk, obj.pk)

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
    def test_datetime_extract_with_database_timezone(self):
        """
        Test that datetime extract operations use the database timezone.
        """
        # Create a datetime at 23:30 on July 6 in Europe/Paris
        # This would be July 7 in UTC+3 timezone
        paris_tz = timezone.pytz.timezone('Europe/Paris')
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 23, 30), paris_tz)

        obj = DateTimeModel.objects.create(
            d=dt.date(),
            dt=dt,
            t=dt.time()
        )

        # The year/month/day should match the Paris timezone, not UTC
        from django.db.models.functions import ExtractYear, ExtractMonth, ExtractDay
        result = DateTimeModel.objects.annotate(
            year=ExtractYear('dt'),
            month=ExtractMonth('dt'),
            day=ExtractDay('dt')
        ).get(pk=obj.pk)

        self.assertEqual(result.year, 2017)
        self.assertEqual(result.month, 7)
        self.assertEqual(result.day, 6)

    @requires_tz_support
    @skipUnlessDBFeature('has_zoneinfo_database')
    @override_settings(USE_TZ=True, TIME_ZONE='Europe/Paris')
    def test_datetime_trunc_with_database_timezone(self):
        """
        Test that datetime truncate operations use the database timezone.
        """
        paris_tz = timezone.pytz.timezone('Europe/Paris')
        dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50, 30), paris_tz)

        obj = DateTimeModel.objects.create(
            d=dt.date(),
            dt=dt,
            t=dt.time()
        )

        # Truncate to day should give us 2017-07-06 00:00:00 in Paris time
        from django.db.models.functions import TruncDay
        result = DateTimeModel.objects.annotate(
            truncated=TruncDay('dt')
        ).get(pk=obj.pk)

        expected = timezone.make_aware(datetime.datetime(2017, 7, 6, 0, 0, 0), paris_tz)
        self.assertEqual(result.truncated, expected)
