"""
Test that SimpleLazyObject works with nested subquery annotations.
Regression test for issue where SimpleLazyObject fails with int() conversion.
"""
from django.contrib.auth.models import User
from django.db import models
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject


class A(models.Model):
    class Meta:
        app_label = 'queries'


class B(models.Model):
    a = models.ForeignKey(A, on_delete=models.CASCADE)

    class Meta:
        app_label = 'queries'


class C(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        app_label = 'queries'


class SimpleLazyObjectSubqueryTests(TestCase):
    """
    Test that SimpleLazyObject works correctly with nested subquery annotations.
    """

    def test_simplelazyobject_in_nested_subquery_annotation(self):
        """
        SimpleLazyObject should work when used in a filter with nested subquery.
        Prior to the fix, this would raise:
        TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
        """
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )
        user = SimpleLazyObject(lambda: User.objects.create_user("testuser"))

        # This should not raise TypeError
        queryset = A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=user
        )

        # The query should be valid (even if it returns no results)
        list(queryset)  # Force evaluation

    def test_simplelazyobject_with_integer_field(self):
        """
        Test that SimpleLazyObject wrapping an integer works with IntegerField filtering.
        """
        user = User.objects.create_user("testuser")
        lazy_user_id = SimpleLazyObject(lambda: user.id)

        # This should not raise TypeError
        queryset = User.objects.filter(id=lazy_user_id)
        result = list(queryset)

        # Should return the user
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].id, user.id)
