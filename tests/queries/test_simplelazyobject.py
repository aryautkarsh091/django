"""
Test SimpleLazyObject with nested subquery annotations.
Regression test for issue where SimpleLazyObject could not be used
with nested subquery annotations after commit 35431298226165986ad07e91f9d3aca721ff38ec
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Author, ExtraInfo, Note


class SimpleLazyObjectSubqueryTestCase(TestCase):
    """Test SimpleLazyObject usage in queryset filters with nested subqueries."""

    @classmethod
    def setUpTestData(cls):
        # Create test data
        cls.user1 = User.objects.create_user('user1')
        cls.user2 = User.objects.create_user('user2')

        # Create some test objects
        note1 = Note.objects.create(note='Note 1', misc='misc1')
        note2 = Note.objects.create(note='Note 2', misc='misc2')

        extra1 = ExtraInfo.objects.create(info='Extra 1', note=note1, value=1)
        extra2 = ExtraInfo.objects.create(info='Extra 2', note=note2, value=2)

        cls.author1 = Author.objects.create(name='Author 1', num=1, extra=extra1)
        cls.author2 = Author.objects.create(name='Author 2', num=2, extra=extra2)

    def test_simplelazyobject_with_nested_subquery_annotation(self):
        """
        Test that SimpleLazyObject can be used in queryset filters with nested subquery annotations.
        This is a regression test for the bug where int() was called directly on SimpleLazyObject.
        """
        # Create a nested subquery that gets author.extra.value from related authors
        author_values = (
            Author.objects.filter(extra=OuterRef("pk"))
            .annotate(extra_value=Subquery(ExtraInfo.objects.filter(pk=OuterRef("extra")).values("value")))
            .values("extra_value")
        )

        # Use SimpleLazyObject for the filter value (simulates request.user scenario)
        value_to_match = SimpleLazyObject(lambda: 1)

        # This should not raise TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
        result = ExtraInfo.objects.annotate(extra_value=Subquery(author_values)).filter(
            extra_value=value_to_match
        )

        # Verify the query executes successfully - just check it doesn't raise an error
        # The important thing is that SimpleLazyObject is properly unwrapped
        list(result)  # Force evaluation

    def test_simplelazyobject_with_user_pk_filter(self):
        """
        Test SimpleLazyObject wrapping User.pk in nested subquery filter.
        This simulates the real-world scenario with request.user.pk.
        """
        # Create a nested subquery that retrieves user PKs
        user_pks = (
            ExtraInfo.objects.filter(note=OuterRef("note"))
            .annotate(user_pk=Subquery(User.objects.filter(pk=self.user1.pk).values("pk")))
            .values("user_pk")
        )

        # Wrap user.pk in SimpleLazyObject (simulates request.user.pk)
        lazy_user_pk = SimpleLazyObject(lambda: self.user1.pk)

        # This should work without raising TypeError
        result = ExtraInfo.objects.annotate(user_pk=Subquery(user_pks)).filter(
            user_pk=lazy_user_pk
        )

        # The query should execute successfully
        list(result)  # Force evaluation

    def test_simplelazyobject_integer_conversion(self):
        """Test that SimpleLazyObject wrapping an integer works in filters."""
        lazy_num = SimpleLazyObject(lambda: 1)

        # This should work for simple integer field filters
        result = Author.objects.filter(num=lazy_num)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().name, 'Author 1')

    def test_simplelazyobject_with_model_instance(self):
        """Test that SimpleLazyObject wrapping a model instance works in filters."""
        extra = ExtraInfo.objects.first()
        lazy_extra = SimpleLazyObject(lambda: extra)

        # This should work for foreign key filters
        result = Author.objects.filter(extra=lazy_extra)
        self.assertEqual(result.count(), 1)
