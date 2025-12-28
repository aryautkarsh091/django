"""
Tests for database-level TIME_ZONE setting with datetime lookups.

This tests the fix for issue where TIME_ZONE value in DATABASES settings
is not used when making dates timezone-aware on MySQL, SQLite, and Oracle.
"""
import datetime
from unittest import mock

from django.test import TestCase, override_settings, skipIfDBFeature, skipUnlessDBFeature
from django.utils import timezone

from .models import SchoolClass


@override_settings(USE_TZ=True, TIME_ZONE='America/New_York')
class DatabaseTimeZoneDateLookupTests(TestCase):
    """
    Test that date lookups respect the database TIME_ZONE setting.

    When USE_TZ is True and the database doesn't support time zones
    (MySQL, SQLite, Oracle), Django stores datetimes as naive values
    in the database according to the database TIME_ZONE setting.

    Date lookups should convert from the database timezone to the
    Django app timezone, not assume UTC.
    """

    @skipIfDBFeature('supports_timezones')
    def test_date_lookup_with_database_timezone(self):
        """
        Test that __date lookup works correctly when database TIME_ZONE
        is set to a non-UTC timezone.
        """
        # Create a datetime in New York timezone (UTC-5 or UTC-4 depending on DST)
        # Using July to avoid DST complications: EDT is UTC-4
        dt_ny = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50, 0),
            timezone.get_current_timezone()  # America/New_York
        )

        # Create a SchoolClass with this datetime
        school_class = SchoolClass.objects.create(
            year=2017,
            day='Thursday',
            last_updated=dt_ny
        )

        # The date in New York timezone is 2017-07-06
        # This should match when we query with __date lookup
        date_ny = dt_ny.date()

        # This should work regardless of database TIME_ZONE setting
        self.assertTrue(
            SchoolClass.objects.filter(last_updated__date=date_ny).exists(),
            "Date lookup should work with database timezone setting"
        )

        # Also test that the retrieved object has the correct datetime
        retrieved = SchoolClass.objects.get(pk=school_class.pk)
        self.assertEqual(retrieved.last_updated, dt_ny)

    @skipIfDBFeature('supports_timezones')
    def test_date_lookup_with_custom_database_timezone(self):
        """
        Test date lookup with a custom database TIME_ZONE setting
        that differs from Django's TIME_ZONE.
        """
        # Simulate a database connection with TIME_ZONE set to 'Europe/Paris'
        from django.db import connection

        # Store original timezone_name
        original_tz_name = connection.timezone_name

        # Mock the timezone_name to simulate database TIME_ZONE setting
        with mock.patch.object(type(connection), 'timezone_name', new_callable=mock.PropertyMock) as mock_tz:
            mock_tz.return_value = 'Europe/Paris'

            # Create a datetime: 2017-07-06 20:50:00 in Paris (CEST, UTC+2)
            # This is 2017-07-06 18:50:00 UTC
            # In New York (EDT, UTC-4) this is 2017-07-06 14:50:00
            paris_tz = timezone.pytz.timezone('Europe/Paris')
            dt_paris = paris_tz.localize(datetime.datetime(2017, 7, 6, 20, 50, 0))

            # Convert to New York time (Django's TIME_ZONE)
            dt_ny = dt_paris.astimezone(timezone.get_current_timezone())

            # Create object with New York time
            # Django will convert it to database timezone (Paris) when storing
            school_class = SchoolClass.objects.create(
                year=2017,
                day='Thursday',
                last_updated=dt_ny  # This is 14:50 in NY, will be stored as 20:50 in Paris
            )

            # Query with the New York date (2017-07-06)
            date_ny = dt_ny.date()  # 2017-07-06

            # The date lookup should convert from Paris time (20:50) to NY time (14:50)
            # Both are on 2017-07-06, so this should match
            result = SchoolClass.objects.filter(last_updated__date=date_ny)
            self.assertTrue(
                result.exists(),
                "Date lookup should work when database timezone differs from Django timezone"
            )

    @skipIfDBFeature('supports_timezones')
    def test_datetime_extract_with_database_timezone(self):
        """
        Test that datetime extract operations respect database TIME_ZONE.
        """
        # Create a datetime at 23:30 on July 6 in New York
        dt_ny = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 30, 0),
            timezone.get_current_timezone()
        )

        SchoolClass.objects.create(
            year=2017,
            day='Thursday',
            last_updated=dt_ny
        )

        # Extract operations should work in the Django timezone
        result = SchoolClass.objects.filter(last_updated__hour=23)
        self.assertTrue(
            result.exists(),
            "Hour extraction should work with timezone conversion"
        )

        result = SchoolClass.objects.filter(last_updated__day=6)
        self.assertTrue(
            result.exists(),
            "Day extraction should work with timezone conversion"
        )

    @skipIfDBFeature('supports_timezones')
    def test_date_lookup_near_midnight(self):
        """
        Test date lookups near midnight when timezone conversion matters.
        """
        # Create a datetime at 23:50 on July 6 in New York
        # If database timezone is different, it might be stored as July 7
        dt_ny = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 23, 50, 0),
            timezone.get_current_timezone()
        )

        SchoolClass.objects.create(
            year=2017,
            day='Thursday',
            last_updated=dt_ny
        )

        # Query should find it by the New York date (July 6)
        date_ny = dt_ny.date()
        result = SchoolClass.objects.filter(last_updated__date=date_ny)
        self.assertTrue(
            result.exists(),
            "Date lookup near midnight should work correctly with timezone conversion"
        )

        # Should not find it on July 7 in New York timezone
        date_next = date_ny + datetime.timedelta(days=1)
        result = SchoolClass.objects.filter(last_updated__date=date_next)
        self.assertFalse(
            result.exists(),
            "Should not match the next day's date"
        )


@override_settings(USE_TZ=True, TIME_ZONE='UTC')
class DatabaseTimeZoneUTCTests(TestCase):
    """
    Test that date lookups work correctly when Django TIME_ZONE is UTC.
    """

    @skipIfDBFeature('supports_timezones')
    def test_date_lookup_utc(self):
        """
        Test date lookup when both Django and database use UTC.
        """
        dt_utc = timezone.make_aware(
            datetime.datetime(2017, 7, 6, 20, 50, 0),
            timezone.utc
        )

        SchoolClass.objects.create(
            year=2017,
            day='Thursday',
            last_updated=dt_utc
        )

        # Should work with UTC date
        date_utc = dt_utc.date()
        result = SchoolClass.objects.filter(last_updated__date=date_utc)
        self.assertTrue(
            result.exists(),
            "Date lookup should work when using UTC"
        )
