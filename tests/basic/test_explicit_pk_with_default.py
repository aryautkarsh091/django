"""
Regression tests for saving model instances with explicit pk values
when the pk field has a default.

Refs: https://code.djangoproject.com/ticket/xxxxx
"""
from django.test import TestCase

from .models import PrimaryKeyWithDefault


class ExplicitPKWithDefaultTests(TestCase):
    """Test that explicit pk values work correctly with pk fields that have defaults."""

    def test_save_with_explicit_pk_updates_existing_record(self):
        """
        When saving an instance with an explicitly set pk value (where pk has a default),
        Django should attempt UPDATE first, then INSERT if needed.
        This is a regression test for the behavior change in Django 3.0.

        In Django 2.2: Explicit pk → UPDATE attempt, then INSERT if no rows updated
        In Django 3.0 (bug): Explicit pk → INSERT only (causes IntegrityError)
        After fix: Same as Django 2.2 behavior
        """
        # Create an instance (pk auto-generated from default)
        s0 = PrimaryKeyWithDefault.objects.create()
        original_pk = s0.uuid
        self.assertIsNotNone(original_pk)

        # Create a new instance with the same pk (explicitly set)
        # This should result in UPDATE, not INSERT
        s1 = PrimaryKeyWithDefault(uuid=original_pk)
        s1.save()  # Should not raise IntegrityError

        # Verify only one instance exists (UPDATE happened, not INSERT)
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        s_reloaded = PrimaryKeyWithDefault.objects.get(uuid=original_pk)
        self.assertEqual(s_reloaded.uuid, original_pk)

    def test_save_without_explicit_pk_uses_optimization(self):
        """
        When saving an instance without an explicit pk (pk has a default),
        Django should skip UPDATE and go straight to INSERT (optimization).
        """
        # Create instance without specifying pk - should use 1 query (INSERT only)
        with self.assertNumQueries(1):
            s = PrimaryKeyWithDefault()
            s.save()

        # Verify it was created
        self.assertIsNotNone(s.uuid)
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)

    def test_save_with_new_explicit_pk_inserts(self):
        """
        When saving an instance with an explicitly set pk that doesn't exist yet,
        Django should attempt UPDATE (which returns 0 rows), then INSERT.
        """
        import uuid

        # Create instance with explicit pk that doesn't exist
        new_uuid = uuid.uuid4()
        s = PrimaryKeyWithDefault(uuid=new_uuid)
        s.save()

        # Verify it was created
        self.assertEqual(PrimaryKeyWithDefault.objects.count(), 1)
        s_reloaded = PrimaryKeyWithDefault.objects.get(uuid=new_uuid)
        self.assertEqual(s_reloaded.uuid, new_uuid)
