"""
Tests for SimpleLazyObject in queryset filters with nested subqueries.
Regression test for issue with SimpleLazyObject in nested subquery annotations.
"""
from django.contrib.auth.models import User
from django.db import models
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject


# Test models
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
    def test_simplelazyobject_in_nested_subquery(self):
        """
        Test that SimpleLazyObject can be used in a queryset filter with
        nested subquery annotations.
        """
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )
        user = SimpleLazyObject(lambda: User.objects.create_user("testuser"))
        # This should not raise TypeError: int() argument must be a string...
        queryset = A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=user
        )
        # Force evaluation to ensure the query executes
        list(queryset)

    def test_simplelazyobject_in_simple_filter(self):
        """
        Test that SimpleLazyObject works in a simple foreign key filter.
        """
        user = SimpleLazyObject(lambda: User.objects.create_user("testuser2"))
        # This should work without raising an exception
        queryset = C.objects.filter(owner=user)
        list(queryset)

    def test_simplelazyobject_with_direct_pk_filter(self):
        """
        Test that SimpleLazyObject works when filtering by primary key directly.
        """
        user = SimpleLazyObject(lambda: User.objects.create_user("testuser3"))
        # This should work without raising an exception
        queryset = User.objects.filter(pk=user)
        list(queryset)
