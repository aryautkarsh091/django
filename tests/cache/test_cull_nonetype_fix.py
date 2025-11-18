"""
Regression test for the _cull NoneType error fix.

This tests the scenario where cursor.fetchone() might return None
in the _cull method, which was causing:
'NoneType' object is not subscriptable

See: https://code.djangoproject.com/ticket/XXXXX
"""
from unittest import mock

from django.core.cache import cache
from django.core.cache.backends.db import DatabaseCache
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import override_settings


@override_settings(
    CACHES={
        'default': {
            'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'test_cache_table',
            'OPTIONS': {
                'MAX_ENTRIES': 5,
                'CULL_FREQUENCY': 2,
            }
        }
    }
)
class CullNoneTypeRegressionTest(TransactionTestCase):
    """
    Test that _cull handles None result from cursor.fetchone() gracefully.

    This can occur in race conditions or when the culling query returns
    no results due to concurrent deletions.
    """

    available_apps = ['cache']

    def setUp(self):
        from django.core import management
        management.call_command('createcachetable', verbosity=0)

    def tearDown(self):
        from django.db import connection
        with connection.cursor() as cursor:
            table_name = connection.ops.quote_name('test_cache_table')
            cursor.execute('DROP TABLE %s' % table_name)

    def test_cull_handles_none_result_gracefully(self):
        """
        Test that _cull doesn't crash when fetchone() returns None.

        This simulates the scenario where the cache_key_culling_sql()
        query returns no results (e.g., due to race conditions or
        concurrent deletions).
        """
        from django.db import connections

        # Get the cache instance
        test_cache = cache

        # Add some entries to trigger culling
        for i in range(10):
            test_cache.set(f'key{i}', f'value{i}')

        # Now mock the cursor.fetchone to return None for the culling query
        # This simulates the race condition where the query returns no results
        original_cursor_class = connections['default'].cursor().__class__

        class MockCursor:
            """Mock cursor that returns None for the culling query."""

            def __init__(self, cursor):
                self._cursor = cursor
                self._call_count = 0

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return self._cursor.__exit__(*args)

            def execute(self, *args, **kwargs):
                result = self._cursor.execute(*args, **kwargs)
                self._call_count += 1
                return result

            def fetchone(self):
                # Return None for the culling query (simulating empty result)
                # This happens after the cache_key_culling_sql() query
                sql = getattr(self._cursor, '_last_executed', None)
                if self._call_count >= 3 and 'ORDER BY' in str(sql or ''):
                    # This is the culling query - return None to simulate the bug
                    return None
                return self._cursor.fetchone()

            def __getattr__(self, name):
                return getattr(self._cursor, name)

        # Patch the cursor to return None for culling query
        original_cursor = connections['default'].cursor

        def mock_cursor(*args, **kwargs):
            real_cursor = original_cursor(*args, **kwargs)
            return MockCursor(real_cursor)

        with mock.patch.object(connections['default'], 'cursor', mock_cursor):
            # This should not raise 'NoneType' object is not subscriptable
            try:
                # Trigger culling by adding more entries
                test_cache.set('trigger_cull', 'value')
                # If we get here without exception, the fix works
                success = True
            except TypeError as e:
                if "'NoneType' object is not subscriptable" in str(e):
                    self.fail("_cull raised NoneType error - fix not working!")
                raise

        self.assertTrue(success, "Culling completed without NoneType error")

    def test_cull_with_valid_results(self):
        """
        Test that _cull still works correctly with valid results.
        """
        test_cache = cache

        # Add entries to trigger culling
        for i in range(10):
            test_cache.set(f'key{i}', f'value{i}', timeout=1000)

        # Verify that some keys still exist (culling happened)
        # The exact count depends on CULL_FREQUENCY and MAX_ENTRIES
        existing_keys = 0
        for i in range(10):
            if test_cache.has_key(f'key{i}'):
                existing_keys += 1

        # After culling, we should have fewer than 10 keys
        self.assertLess(existing_keys, 10,
                        "Culling should have removed some keys")
        self.assertGreater(existing_keys, 0,
                          "Some keys should still exist after culling")
