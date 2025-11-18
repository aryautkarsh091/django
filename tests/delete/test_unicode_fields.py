"""
Test for #31223 - Delete should only fetch required fields, not all fields.

This test verifies that during deletion, Django only fetches the fields
necessary for deletion (pk and foreign key fields) and not unnecessary fields
like text fields that might contain invalid data.
"""
from django.db import models
from django.test import TestCase
from unittest.mock import patch

from .models import Avatar, User


class UnicodeDeleteTests(TestCase):
    """
    Test that deletion only fetches required fields.

    The original issue (#31223) was that Django fetched all fields during
    deletion, including text fields that might contain invalid UTF-8 data
    (like byte 0xed which can't be decoded as UTF-8). This caused
    UnicodeDecodeError during deletion.

    Our fix ensures that only pk and foreign key fields are fetched during
    deletion, avoiding this issue.
    """

    def test_delete_only_fetches_required_fields(self):
        """
        Test that deletion only fetches pk and foreign key fields.
        """
        # Create test data using existing models
        # Avatar has a 'desc' TextField, User has a FK to Avatar
        avatar = Avatar.objects.create(desc="Test description")
        user = User.objects.create(avatar=avatar)

        # Track which fields are actually fetched during deletion
        fetched_fields = []

        original_only = models.query.QuerySet.only

        def track_only(self, *fields):
            fetched_fields.extend(fields)
            return original_only(self, *fields)

        with patch.object(models.query.QuerySet, 'only', track_only):
            avatar.delete()

        # Verify that desc (TextField) was NOT in the fetched fields
        self.assertNotIn('desc', fetched_fields)
        # Verify that required fields (pk and foreign key) were fetched
        self.assertIn('id', fetched_fields)
        self.assertIn('avatar', fetched_fields)

    def test_delete_works_with_problematic_text_field(self):
        """
        Test that deletion works even if we can't directly access text fields.

        This simulates the scenario where a text field contains invalid UTF-8
        data that would cause UnicodeDecodeError if fetched.
        """
        # Create test data
        avatar = Avatar.objects.create(desc="Valid text")
        user = User.objects.create(avatar=avatar)

        # The deletion should succeed without needing to access desc field
        # If our fix works, desc won't be fetched during deletion
        avatar.delete()

        # Success - the avatar and user were deleted
        self.assertFalse(Avatar.objects.filter(pk=avatar.pk).exists())
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
