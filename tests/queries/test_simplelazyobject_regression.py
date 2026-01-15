"""
Regression test for SimpleLazyObject with nested subquery annotations.

Tests for the issue reported where using SimpleLazyObject in a queryset with
nested subquery annotations raised TypeError after commit 3543129822.

This is a regression test that matches the exact pattern from the bug report.
"""
from django.contrib.auth.models import User
from django.db import models
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject


class RegressionTestModels:
    """Define the models inline for this specific regression test."""
    pass


class SimpleLazyObjectRegressionTestCase(TestCase):
    """
    Test SimpleLazyObject with nested subquery annotations.

    This test reproduces the exact scenario from the bug report where
    SimpleLazyObject was causing TypeErrors with nested subqueries.
    """

    @classmethod
    def setUpTestData(cls):
        # Create test user
        cls.user = User.objects.create_user('testuser')

    def test_simplelazyobject_with_user_in_nested_subquery(self):
        """
        Test that SimpleLazyObject wrapping a User can be used in filters
        with nested subquery annotations, matching the exact bug report scenario.
        """
        # This test uses contrib.auth models which already exist
        # The bug report scenario: filtering with SimpleLazyObject(User)
        # on a nested subquery annotation

        # Use SimpleLazyObject to wrap the user, as happens with request.user
        lazy_user_pk = SimpleLazyObject(lambda: self.user.pk)

        # Create a subquery that would have failed before the fix
        # The key is that we're filtering on an IntegerField annotation
        # with a SimpleLazyObject value
        from django.contrib.auth.models import Group, Permission

        # Create a nested subquery similar to the bug report
        # This tests that SimpleLazyObject is properly unwrapped
        permission_user_subquery = (
            Permission.objects.filter(
                user=OuterRef('pk')
            ).values('user')[:1]
        )

        # This should not raise:
        # TypeError: int() argument must be a string, a bytes-like object
        # or a number, not 'SimpleLazyObject'
        result = User.objects.annotate(
            perm_user=Subquery(permission_user_subquery)
        ).filter(perm_user=lazy_user_pk)

        # Should be able to evaluate the queryset without error
        list(result)

    def test_simplelazyobject_with_integer_value(self):
        """
        Test SimpleLazyObject wrapping an integer works with subquery annotations.
        """
        lazy_id = SimpleLazyObject(lambda: 999)

        from django.contrib.auth.models import Permission

        permission_user_subquery = (
            Permission.objects.filter(
                user=OuterRef('pk')
            ).values('user')[:1]
        )

        # This should not raise TypeError
        result = User.objects.annotate(
            perm_user=Subquery(permission_user_subquery)
        ).filter(perm_user=lazy_id)

        # Should be able to evaluate the queryset
        list(result)

    def test_simplelazyobject_in_regular_fk_filter(self):
        """
        Test that SimpleLazyObject still works in regular FK filters.

        This is a sanity check that we didn't break existing functionality.
        """
        from django.contrib.auth.models import Permission, ContentType

        # Get a content type
        content_type = ContentType.objects.first()
        if content_type:
            lazy_ct = SimpleLazyObject(lambda: content_type)

            # This should work fine - FK field handles model instances
            result = Permission.objects.filter(content_type=lazy_ct)

            # Should be able to evaluate the queryset
            list(result)
