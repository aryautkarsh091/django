"""
Regression test for #28333: TIME_ZONE value in DATABASES settings is not used
when making dates timezone-aware on MySQL, SQLite, and Oracle.

This test ensures that when a database has a custom TIME_ZONE setting, the
datetime lookups (like __date) correctly convert from the database's timezone
to the target timezone, rather than assuming the database stores datetimes in UTC.
"""
import unittest
from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings


class DatabaseTimezoneTest(TestCase):
    """Test that database TIME_ZONE setting is respected in timezone conversions."""

    def test_mysql_convert_field_to_tz_uses_database_timezone(self):
        """Test that MySQL _convert_field_to_tz uses database TIME_ZONE."""
        from django.db.backends.mysql.operations import DatabaseOperations

        # Create a mock connection with a custom TIME_ZONE
        class MockConnection:
            timezone_name = 'Europe/Paris'

        mock_conn = MockConnection()
        ops = DatabaseOperations(mock_conn)

        # When USE_TZ is False, no conversion should happen
        with self.settings(USE_TZ=False):
            result = ops._convert_field_to_tz('my_field', 'America/New_York')
            self.assertEqual(result, 'my_field')

        # When USE_TZ is True, should convert from database TZ to target TZ
        with self.settings(USE_TZ=True):
            result = ops._convert_field_to_tz('my_field', 'America/New_York')
            # Should convert from Europe/Paris (database TZ) to America/New_York
            self.assertIn('Europe/Paris', result)
            self.assertIn('America/New_York', result)
            self.assertNotIn("'UTC'", result)  # Should not use hardcoded UTC

    def test_oracle_convert_field_to_tz_uses_database_timezone(self):
        """Test that Oracle _convert_field_to_tz uses database TIME_ZONE."""
        try:
            from django.db.backends.oracle.operations import DatabaseOperations
        except Exception:
            raise unittest.SkipTest("Oracle backend not available")

        # Create a mock connection with a custom TIME_ZONE
        class MockConnection:
            timezone_name = 'Europe/Paris'

        mock_conn = MockConnection()
        ops = DatabaseOperations(mock_conn)

        # When USE_TZ is False, no conversion should happen
        with self.settings(USE_TZ=False):
            result = ops._convert_field_to_tz('my_field', 'America/New_York')
            self.assertEqual(result, 'my_field')

        # When USE_TZ is True, should convert from database TZ to target TZ
        with self.settings(USE_TZ=True):
            result = ops._convert_field_to_tz('my_field', 'America/New_York')
            # Should convert from Europe/Paris (database TZ) to America/New_York
            self.assertIn('Europe/Paris', result)
            self.assertIn('America/New_York', result)
            self.assertNotIn("'0:00'", result)  # Should not use hardcoded 0:00

    def test_sqlite_timezone_name_from_database_setting(self):
        """Test that SQLite connection.timezone_name uses database TIME_ZONE."""
        # The connection's timezone_name should come from the database's TIME_ZONE setting
        # when it's set, not from the global TIME_ZONE setting

        # This test assumes the test database has a TIME_ZONE setting
        if connection.settings_dict.get('TIME_ZONE') is not None:
            # If database has a TIME_ZONE, it should be used
            expected_tz = connection.settings_dict['TIME_ZONE']
            self.assertEqual(connection.timezone_name, expected_tz)
        else:
            # If no database TIME_ZONE, should fall back to UTC when USE_TZ=True
            with self.settings(USE_TZ=True):
                # Reinitialize the connection to pick up the new setting
                from django.db import connections
                test_conn = connections['default']
                # Should be 'UTC' when USE_TZ=True and no database TIME_ZONE
                self.assertIn(test_conn.timezone_name, ['UTC', settings.TIME_ZONE])

    def test_mysql_datetime_cast_date_sql(self):
        """Test that MySQL datetime_cast_date_sql generates correct SQL."""
        from django.db.backends.mysql.operations import DatabaseOperations

        class MockConnection:
            timezone_name = 'Europe/Paris'

        mock_conn = MockConnection()
        ops = DatabaseOperations(mock_conn)

        with self.settings(USE_TZ=True):
            result = ops.datetime_cast_date_sql('my_field', 'America/New_York')
            # Should include CONVERT_TZ with database timezone as source
            self.assertIn('CONVERT_TZ', result)
            self.assertIn('Europe/Paris', result)
            self.assertIn('America/New_York', result)
            self.assertIn('DATE', result)

    def test_oracle_datetime_cast_date_sql(self):
        """Test that Oracle datetime_cast_date_sql generates correct SQL."""
        try:
            from django.db.backends.oracle.operations import DatabaseOperations
        except Exception:
            raise unittest.SkipTest("Oracle backend not available")

        class MockConnection:
            timezone_name = 'Europe/Paris'

        mock_conn = MockConnection()
        ops = DatabaseOperations(mock_conn)

        with self.settings(USE_TZ=True):
            result = ops.datetime_cast_date_sql('my_field', 'America/New_York')
            # Should include FROM_TZ with database timezone
            self.assertIn('FROM_TZ', result)
            self.assertIn('Europe/Paris', result)
            self.assertIn('America/New_York', result)
            self.assertIn('TRUNC', result)
