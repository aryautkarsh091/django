"""
Test for SimpleLazyObject with nested subquery annotations.
Regression test for #31426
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


class SimpleLazyObjectSubqueryTest(TestCase):
    """Test SimpleLazyObject usage in subquery annotations."""

    def test_simplelazyobject_in_nested_subquery_annotation(self):
        """SimpleLazyObject should work with nested subquery annotations."""
        # Create a test user wrapped in SimpleLazyObject
        user = SimpleLazyObject(lambda: User.objects.create_user("testuser"))

        # Create the nested subquery annotation
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )

        # This should not raise TypeError
        queryset = A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=user
        )

        # The queryset should compile without error
        str(queryset.query)

    def test_simplelazyobject_in_simple_filter(self):
        """SimpleLazyObject should work in simple filters."""
        user = SimpleLazyObject(lambda: User.objects.create_user("testuser2"))

        # This should not raise TypeError
        queryset = C.objects.filter(owner=user)

        # The queryset should compile without error
        str(queryset.query)

    def test_simplelazyobject_with_actual_data(self):
        """Test SimpleLazyObject with actual database operations."""
        # Create actual data
        user = User.objects.create_user("testuser3")
        a_instance = A.objects.create()
        b_instance = B.objects.create(a=a_instance)
        c_instance = C.objects.create(owner=user)

        # Wrap user in SimpleLazyObject
        lazy_user = SimpleLazyObject(lambda: User.objects.get(username="testuser3"))

        # Test with nested subquery
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )

        queryset = A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=lazy_user
        )

        # Should be able to execute the query
        list(queryset)

        # Test with simple filter
        queryset2 = C.objects.filter(owner=lazy_user)
        self.assertEqual(queryset2.count(), 1)
        self.assertEqual(queryset2.first(), c_instance)
