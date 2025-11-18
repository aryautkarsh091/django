"""
Test for SimpleLazyObject in queries with nested subquery annotations.
Regression test for issue where SimpleLazyObject fails with nested subquery.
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


class SimpleLazyObjectSubqueryTestCase(TestCase):
    """Test SimpleLazyObject works with nested subquery annotations."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('testuser')
        cls.a_instance = A.objects.create()
        cls.b_instance = B.objects.create(a=cls.a_instance)
        cls.c_instance = C.objects.create(owner=cls.user)

    def test_simplelazyobject_with_nested_subquery(self):
        """SimpleLazyObject should work in filters with nested subquery annotations."""
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )

        # Use SimpleLazyObject wrapping a User's pk (since owner_user is an integer field)
        lazy_user_id = SimpleLazyObject(lambda: self.user.pk)

        # This should not raise TypeError
        result = A.objects.annotate(
            owner_user=Subquery(owner_user)
        ).filter(owner_user=lazy_user_id)

        # Verify query executes successfully
        list(result)

    def test_simplelazyobject_with_integer_field(self):
        """SimpleLazyObject should work with integer field comparisons."""
        lazy_user_id = SimpleLazyObject(lambda: self.user.id)

        # This should not raise TypeError
        result = User.objects.filter(id=lazy_user_id)

        # Verify query returns the correct user
        self.assertEqual(list(result), [self.user])

    def test_simplelazyobject_with_foreignkey(self):
        """SimpleLazyObject should work with ForeignKey lookups."""
        # Use SimpleLazyObject wrapping a User instance for ForeignKey lookup
        lazy_user = SimpleLazyObject(lambda: self.user)

        # This should not raise TypeError
        result = C.objects.filter(owner=lazy_user)

        # Verify query returns the correct C instance
        self.assertEqual(list(result), [self.c_instance])
