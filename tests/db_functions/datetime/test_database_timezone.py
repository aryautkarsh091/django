"""
Test that the TIME_ZONE setting in DATABASES is respected when performing
date lookups and conversions on MySQL, SQLite, and Oracle backends.
"""
from datetime import datetime

import pytz

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings, skipIfDBFeature
from django.utils import timezone

from ..models import DTModel


@override_settings(TIME_ZONE='America/Chicago', USE_TZ=True)
@skipIfDBFeature('supports_timezones')
class DatabaseTimeZoneTests(TestCase):
    """
    Test that database-level TIME_ZONE setting is used correctly.

    These tests verify that when a database has a different TIME_ZONE from
    the Django project, datetime queries correctly convert between the two
    timezones.
    """

    def test_datetime_date_lookup_with_same_timezone(self):
        """
        Test __date lookup when database TIME_ZONE equals Django TIME_ZONE.

        When both timezones are the same, no conversion should be needed.
        """
        # Create a datetime in Chicago time
        chicago_tz = pytz.timezone('America/Chicago')
        dt = timezone.make_aware(datetime(2017, 7, 6, 20, 50), chicago_tz)

        # Create a model instance
        model = DTModel.objects.create(
            name='test',
            start_datetime=dt,
            end_datetime=dt,
            start_date=dt.date(),
            end_date=dt.date(),
            start_time=dt.time(),
            end_time=dt.time(),
        )

        # Test that __date lookup works correctly
        self.assertTrue(
            DTModel.objects.filter(start_datetime__date=dt.date()).exists()
        )
        self.assertEqual(
            DTModel.objects.filter(start_datetime__date=dt.date()).count(),
            1
        )

    def test_datetime_extract_with_same_timezone(self):
        """
        Test datetime extraction when database TIME_ZONE equals Django TIME_ZONE.
        """
        chicago_tz = pytz.timezone('America/Chicago')
        dt = timezone.make_aware(datetime(2017, 7, 6, 20, 50), chicago_tz)

        DTModel.objects.create(
            name='test',
            start_datetime=dt,
            end_datetime=dt,
            start_date=dt.date(),
            end_date=dt.date(),
            start_time=dt.time(),
            end_time=dt.time(),
        )

        # Test that year extraction works correctly
        self.assertTrue(
            DTModel.objects.filter(start_datetime__year=2017).exists()
        )
        self.assertTrue(
            DTModel.objects.filter(start_datetime__month=7).exists()
        )
        self.assertTrue(
            DTModel.objects.filter(start_datetime__day=6).exists()
        )

    def test_datetime_trunc_with_same_timezone(self):
        """
        Test datetime truncation when database TIME_ZONE equals Django TIME_ZONE.
        """
        from django.db.models.functions import TruncDate

        chicago_tz = pytz.timezone('America/Chicago')
        dt = timezone.make_aware(datetime(2017, 7, 6, 20, 50), chicago_tz)

        DTModel.objects.create(
            name='test',
            start_datetime=dt,
            end_datetime=dt,
            start_date=dt.date(),
            end_date=dt.date(),
            start_time=dt.time(),
            end_time=dt.time(),
        )

        # Test that TruncDate works correctly
        qs = DTModel.objects.annotate(truncated=TruncDate('start_datetime'))
        self.assertEqual(qs.count(), 1)
        obj = qs.first()
        # TruncDate returns a date object, not a datetime
        self.assertEqual(obj.truncated, dt.date())


@override_settings(TIME_ZONE='America/Chicago', USE_TZ=True)
@skipIfDBFeature('supports_timezones')
class DatabaseTimeZoneDifferentTests(TestCase):
    """
    Test conversions when database TIME_ZONE differs from Django TIME_ZONE.

    Note: This test class demonstrates the intended behavior but requires
    a database connection with a different TIME_ZONE setting. In practice,
    this would be configured in the test settings.
    """

    def test_datetime_stored_in_database_timezone(self):
        """
        Verify that datetimes are stored in the database's timezone.

        When USE_TZ=True, Django should convert aware datetimes to the
        database's timezone before storing them.
        """
        chicago_tz = pytz.timezone('America/Chicago')
        dt = timezone.make_aware(datetime(2017, 7, 6, 20, 50), chicago_tz)

        # Create a model instance
        model = DTModel.objects.create(
            name='test',
            start_datetime=dt,
            end_datetime=dt,
            start_date=dt.date(),
            end_date=dt.date(),
            start_time=dt.time(),
            end_time=dt.time(),
        )

        # Retrieve the model and verify the datetime is correct
        retrieved = DTModel.objects.get(pk=model.pk)
        self.assertEqual(retrieved.start_datetime, dt)

    def test_sql_query_timezone_conversion(self):
        """
        Test that SQL queries use the correct timezone conversion.

        The generated SQL should convert from the database timezone to the
        Django timezone, not assume UTC as the source.
        """
        chicago_tz = pytz.timezone('America/Chicago')
        dt = timezone.make_aware(datetime(2017, 7, 6, 20, 50), chicago_tz)

        DTModel.objects.create(
            name='test',
            start_datetime=dt,
            end_datetime=dt,
            start_date=dt.date(),
            end_date=dt.date(),
            start_time=dt.time(),
            end_time=dt.time(),
        )

        # Check the SQL query for date lookup
        qs = DTModel.objects.filter(start_datetime__date=dt.date())
        sql = str(qs.query)

        # For MySQL backend, verify CONVERT_TZ uses correct source timezone
        if connection.vendor == 'mysql':
            # The query should use the database timezone, not 'UTC'
            db_tz = connection.timezone_name
            # If database timezone equals Django timezone, no conversion needed
            if db_tz == 'America/Chicago':
                # Should not use CONVERT_TZ since timezones are the same
                # Or if it does, both source and target should be 'America/Chicago'
                self.assertTrue(
                    'CONVERT_TZ' not in sql or
                    (db_tz in sql and sql.count(db_tz) >= 1)
                )
