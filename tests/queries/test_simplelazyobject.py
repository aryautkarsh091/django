"""
Tests for SimpleLazyObject usage in querysets with nested subquery annotations.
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


class SimpleLazyObjectSubqueryTestCase(TestCase):
    """
    Test that SimpleLazyObject works correctly with nested subquery annotations.
    This is a regression test for the issue introduced in commit 35431298226165986ad07e91f9d3aca721ff38ec.
    """

    def test_simplelazyobject_with_nested_subquery_annotation(self):
        """
        Test that SimpleLazyObject can be used as a filter value with nested subquery annotations.
        Prior to the fix, this would fail with:
        TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
        """
        # Create test data
        user = User.objects.create_user('testuser')
        a_obj = A.objects.create()
        c_obj = C.objects.create(owner=user)
        b_obj = B.objects.create(a=a_obj)

        # Create the nested subquery annotation
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )

        # Use SimpleLazyObject as a filter value
        lazy_user = SimpleLazyObject(lambda: user)

        # This should not raise TypeError
        result = A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=lazy_user
        )

        # Verify the query executes successfully
        list(result)

    def test_simplelazyobject_int_conversion(self):
        """
        Test that SimpleLazyObject properly supports int() conversion.
        """
        lazy_int = SimpleLazyObject(lambda: 42)
        self.assertEqual(int(lazy_int), 42)

        # Test with User.pk (which is an IntegerField)
        user = User.objects.create_user('testuser2')
        lazy_user = SimpleLazyObject(lambda: user)
        self.assertEqual(int(lazy_user.pk), user.pk)

    def test_simplelazyobject_float_conversion(self):
        """
        Test that SimpleLazyObject properly supports float() conversion.
        """
        lazy_float = SimpleLazyObject(lambda: 3.14)
        self.assertEqual(float(lazy_float), 3.14)

        lazy_int_to_float = SimpleLazyObject(lambda: 42)
        self.assertEqual(float(lazy_int_to_float), 42.0)
