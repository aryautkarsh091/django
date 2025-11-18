"""
Tests to verify that bulk_create respects max_batch_size when user-provided
batch_size exceeds the database's max batch size.
"""
from unittest.mock import patch

from django.db import connection
from django.test import TestCase, override_settings

from .models import TwoFields


class BulkCreateBatchSizeTests(TestCase):
    """Test that batch_size parameter respects max_batch_size limits."""

    def test_batch_size_respects_max_batch_size(self):
        """
        Test that when user provides a batch_size larger than max_batch_size,
        the effective batch size is min(batch_size, max_batch_size).
        """
        # Create test objects
        objs = [TwoFields(f1=i, f2=i + 1) for i in range(100)]

        # Mock bulk_batch_size to return a small limit (e.g., 10)
        original_bulk_batch_size = connection.ops.bulk_batch_size

        def limited_bulk_batch_size(fields, objs):
            return 10

        connection.ops.bulk_batch_size = limited_bulk_batch_size

        try:
            with override_settings(DEBUG=True):
                connection.queries_log.clear()
                # Request a batch_size of 50, which is larger than max_batch_size of 10
                TwoFields.objects.bulk_create(objs, batch_size=50)

                # Since max_batch_size is 10 and we have 100 objects,
                # we should have 10 INSERT queries (one per batch of 10 objects)
                num_insert_queries = len([q for q in connection.queries if q['sql'].startswith('INSERT')])
                self.assertEqual(num_insert_queries, 10)
        finally:
            connection.ops.bulk_batch_size = original_bulk_batch_size

        # Verify all objects were created
        self.assertEqual(TwoFields.objects.count(), 100)

    def test_batch_size_uses_max_when_not_provided(self):
        """
        Test that when batch_size is not provided, max_batch_size is used.
        """
        # Create test objects
        objs = [TwoFields(f1=i + 200, f2=i + 201) for i in range(50)]

        # Mock bulk_batch_size to return a specific limit
        original_bulk_batch_size = connection.ops.bulk_batch_size

        def limited_bulk_batch_size(fields, objs):
            return 25

        connection.ops.bulk_batch_size = limited_bulk_batch_size

        try:
            with override_settings(DEBUG=True):
                connection.queries_log.clear()
                # Don't provide batch_size, should use max_batch_size of 25
                TwoFields.objects.bulk_create(objs)

                # Should have 2 INSERT queries (2 batches of 25)
                num_insert_queries = len([q for q in connection.queries if q['sql'].startswith('INSERT')])
                self.assertEqual(num_insert_queries, 2)
        finally:
            connection.ops.bulk_batch_size = original_bulk_batch_size

        # Verify all objects were created
        self.assertEqual(TwoFields.objects.count(), 50)

    def test_batch_size_smaller_than_max(self):
        """
        Test that when user provides a batch_size smaller than max_batch_size,
        the user's batch_size is respected.
        """
        # Create test objects
        objs = [TwoFields(f1=i + 300, f2=i + 301) for i in range(60)]

        # Mock bulk_batch_size to return a large limit
        original_bulk_batch_size = connection.ops.bulk_batch_size

        def limited_bulk_batch_size(fields, objs):
            return 100

        connection.ops.bulk_batch_size = limited_bulk_batch_size

        try:
            with override_settings(DEBUG=True):
                connection.queries_log.clear()
                # Request batch_size of 20, which is smaller than max of 100
                TwoFields.objects.bulk_create(objs, batch_size=20)

                # Should have 3 INSERT queries (3 batches of 20)
                num_insert_queries = len([q for q in connection.queries if q['sql'].startswith('INSERT')])
                self.assertEqual(num_insert_queries, 3)
        finally:
            connection.ops.bulk_batch_size = original_bulk_batch_size

        # Verify all objects were created
        self.assertEqual(TwoFields.objects.count(), 60)

    def test_consistency_with_bulk_update(self):
        """
        Test that bulk_create now has the same batch_size logic as bulk_update.
        """
        # This test ensures that both methods use:
        # batch_size = min(batch_size, max_batch_size) if batch_size else max_batch_size

        objs = [TwoFields(f1=i + 400, f2=i + 401) for i in range(50)]

        # Create the objects first without mocking
        created_objs = TwoFields.objects.bulk_create(objs)

        # Fetch the created objects from the database to ensure they have PKs
        # (needed for bulk_update, especially on databases that don't return PKs from bulk_create)
        fetched_objs = list(TwoFields.objects.filter(f1__gte=400, f1__lt=450))

        # Now test bulk_update with mocking to ensure consistency
        original_bulk_batch_size = connection.ops.bulk_batch_size

        def limited_bulk_batch_size(fields, objs):
            return 15

        connection.ops.bulk_batch_size = limited_bulk_batch_size

        try:
            # Update the objects
            for obj in fetched_objs:
                obj.f2 = obj.f2 + 1000

            with override_settings(DEBUG=True):
                connection.queries_log.clear()
                # This should respect max_batch_size of 15
                TwoFields.objects.bulk_update(fetched_objs, ['f2'], batch_size=30)

                # Should have 4 UPDATE queries (ceil(50/15) = 4)
                num_update_queries = len([q for q in connection.queries if q['sql'].startswith('UPDATE')])
                self.assertEqual(num_update_queries, 4)
        finally:
            connection.ops.bulk_batch_size = original_bulk_batch_size

        # Verify updates were applied
        self.assertTrue(
            all(obj.f2 > 1400 for obj in TwoFields.objects.filter(f1__gte=400, f1__lt=450))
        )
