import pickle

from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject
from .models import A, B, C


class TestUtilsSimpleLazyObjectDjangoTestCase(TestCase):

    def test_pickle(self):
        user = User.objects.create_user('johndoe', 'john@example.com', 'pass')
        x = SimpleLazyObject(lambda: user)
        pickle.dumps(x)
        # Try the variant protocol levels.
        pickle.dumps(x, 0)
        pickle.dumps(x, 1)
        pickle.dumps(x, 2)

    def test_nested_subquery_annotation_with_simplelazy_object(self):
        """
        Test using SimpleLazyObject with a nested subquery annotation.

        This is a regression test for the issue where SimpleLazyObject failed
        when used in a queryset filter with a nested subquery annotation.
        Prior to the fix, this would raise:
        TypeError: int() argument must be a string, a bytes-like object or a number,
        not 'SimpleLazyObject'
        """
        # Create test data
        user = User.objects.create_user('testuser')
        a_obj = A.objects.create()
        B.objects.create(a=a_obj)
        C.objects.create(owner=user)

        # Create a nested subquery like in the issue
        owner_user = (
            B.objects.filter(a=OuterRef("pk"))
            .annotate(owner_user=Subquery(C.objects.values("owner")))
            .values("owner_user")
        )

        # This should work with SimpleLazyObject wrapping an integer ID
        lazy_user_id = SimpleLazyObject(lambda: user.id)

        # This query should not raise TypeError about SimpleLazyObject
        # Before the fix, this would raise:
        # TypeError: int() argument must be a string, a bytes-like object or a number,
        # not 'SimpleLazyObject'
        result = list(A.objects.annotate(owner_user=Subquery(owner_user)).filter(
            owner_user=lazy_user_id
        ))

        # The query should execute without errors and can be evaluated
        self.assertIsNotNone(result)
