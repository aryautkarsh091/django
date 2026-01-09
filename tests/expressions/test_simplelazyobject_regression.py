"""
Regression test for SimpleLazyObject with nested subquery annotation.

This test reproduces the exact issue from the bug report to ensure it's fixed.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import ModelA, ModelB, ModelC


class SimpleLazyObjectRegressionTest(TestCase):
    """
    Test case that reproduces the exact bug from the issue description.

    Prior to the fix, using a SimpleLazyObject in a queryset with nested
    subquery annotations would fail with:
    TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
    """

    def test_bug_reproduction(self):
        """
        This is the exact test case from the bug report.

        Prior to commit 35431298226165986ad07e91f9d3aca721ff38ec it was
        possible to use a SimpleLazyObject in a queryset. This test verifies
        that the regression has been fixed.
        """
        # Create a test user
        user = User.objects.create_user("testuser")

        # Create the nested subquery as in the bug report
        owner_user = (
            ModelB.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(ModelC.objects.values("owner")))
            .values("owner_user")
        )

        # Use SimpleLazyObject wrapping the user
        user_lazy = SimpleLazyObject(lambda: user)

        # This should NOT raise TypeError
        queryset = ModelA.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=user_lazy
        )

        # Force query execution - this should work now
        list(queryset)

        # Verify the query was built correctly
        self.assertIn(str(user.id), str(queryset.query))
