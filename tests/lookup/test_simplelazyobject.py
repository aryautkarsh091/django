from django.contrib.auth.models import User
from django.db import models
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject


# Test models
class A(models.Model):
    class Meta:
        app_label = 'lookup'


class B(models.Model):
    a = models.ForeignKey(A, on_delete=models.CASCADE)

    class Meta:
        app_label = 'lookup'


class C(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        app_label = 'lookup'


class SimpleLazyObjectSubqueryTestCase(TestCase):
    """Test that SimpleLazyObject works with nested subquery annotations."""

    def test_simplelazyobject_with_nested_subquery(self):
        """
        Test that using a SimpleLazyObject in a queryset filter with nested
        subquery annotations works correctly.

        This is a regression test for a bug introduced in commit
        35431298226165986ad07e91f9d3aca721ff38ec where SimpleLazyObject
        values were not properly unwrapped before being passed to field
        get_prep_value() methods.
        """
        # Create test user
        user = User.objects.create_user('testuser')

        # Create the nested subquery
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )

        # Wrap user.pk in SimpleLazyObject (since owner_user is an IntegerField)
        lazy_user_pk = SimpleLazyObject(lambda: user.pk)

        # This should not raise TypeError
        queryset = A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=lazy_user_pk
        )

        # Force evaluation of the queryset
        list(queryset)

    def test_simplelazyobject_int_conversion(self):
        """Test that SimpleLazyObject can be converted to int."""
        lazy_int = SimpleLazyObject(lambda: 42)
        self.assertEqual(int(lazy_int), 42)

    def test_simplelazyobject_float_conversion(self):
        """Test that SimpleLazyObject can be converted to float."""
        lazy_float = SimpleLazyObject(lambda: 3.14)
        self.assertEqual(float(lazy_float), 3.14)

    def test_simplelazyobject_complex_conversion(self):
        """Test that SimpleLazyObject can be converted to complex."""
        lazy_complex = SimpleLazyObject(lambda: 1 + 2j)
        self.assertEqual(complex(lazy_complex), 1 + 2j)

    def test_simplelazyobject_index_conversion(self):
        """Test that SimpleLazyObject can be used as an index."""
        lazy_index = SimpleLazyObject(lambda: 5)
        test_list = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
        self.assertEqual(test_list[lazy_index], 5)
