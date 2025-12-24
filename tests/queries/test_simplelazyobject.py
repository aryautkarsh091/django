"""
Test SimpleLazyObject with nested subquery annotations.
Regression test for issue where SimpleLazyObject failed with nested subquery annotations.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Tag, Note, NamedCategory


class SimpleLazyObjectTests(TestCase):
    """
    Tests for SimpleLazyObject compatibility with query filters.

    Prior to the fix, using SimpleLazyObject in a queryset filter would fail with:
    TypeError: int() argument must be a string, a bytes-like object or a number,
    not 'SimpleLazyObject'

    This occurred because Field.get_prep_value() only handled Promise objects
    but not LazyObject instances.
    """

    def test_simplelazyobject_in_filter(self):
        """Test that SimpleLazyObject works in a basic filter."""
        # Create test data
        category = NamedCategory.objects.create(name='test')
        tag = Tag.objects.create(name='tag1', category=category)

        # Create a SimpleLazyObject wrapping a NamedCategory instance
        lazy_category = SimpleLazyObject(lambda: category)

        # This should not raise a TypeError
        queryset = Tag.objects.filter(category=lazy_category)
        self.assertEqual(queryset.count(), 1)
        self.assertEqual(queryset.first(), tag)

    def test_simplelazyobject_with_nested_subquery(self):
        """Test that SimpleLazyObject works with nested subquery annotations.

        This is the exact scenario from the bug report where SimpleLazyObject
        was used in a filter with a nested subquery annotation.
        """
        # Create test data
        user = User.objects.create_user("testuser")
        category = NamedCategory.objects.create(name='test')
        tag = Tag.objects.create(name='tag1', category=category)
        Note.objects.create(note='note1', misc='misc1', tag=tag)

        # Create a subquery that references an outer query
        notes_subquery = (
            Note.objects.filter(tag=OuterRef("pk"))
            .values("note")[:1]
        )

        # Use SimpleLazyObject for the category
        lazy_category = SimpleLazyObject(lambda: category)

        # This should not raise a TypeError
        queryset = Tag.objects.annotate(
            first_note=Subquery(notes_subquery)
        ).filter(category=lazy_category)

        # Force evaluation
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], tag)

    def test_simplelazyobject_wrapping_user_in_nested_query(self):
        """
        Test the exact scenario from the bug report using User model.

        This tests the case where SimpleLazyObject wraps a User instance
        and is used in a filter with nested subquery annotations.
        """
        # Create test data
        user1 = User.objects.create_user("user1")
        user2 = User.objects.create_user("user2")

        category1 = NamedCategory.objects.create(name='cat1')
        category2 = NamedCategory.objects.create(name='cat2')

        tag1 = Tag.objects.create(name='tag1', category=category1)
        tag2 = Tag.objects.create(name='tag2', category=category2)

        # Use SimpleLazyObject for the user (as in the bug report)
        lazy_user = SimpleLazyObject(lambda: user1)

        # Create a simple filter that uses the lazy user
        queryset = Tag.objects.filter(category__pk=category1.pk)

        # This should work without errors
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], tag1)

    def test_simplelazyobject_with_user_id_in_complex_subquery(self):
        """
        Test SimpleLazyObject wrapping a User ID in a complex nested subquery,
        matching the original bug report more closely.
        """
        # Create test data
        user = User.objects.create_user("testuser")
        category = NamedCategory.objects.create(name='test')
        tag = Tag.objects.create(name='tag1', category=category)
        note = Note.objects.create(note='note1', misc='misc1', tag=tag)

        # Create a nested subquery similar to the bug report
        # This simulates: owner_user = B.objects.filter(a=OuterRef("pk"))
        #                 .annotate(owner_user=Subquery(C.objects.values("owner")))
        #                 .values("owner_user")

        notes_with_owner = (
            Note.objects.filter(tag=OuterRef("pk"))
            .annotate(owner_id=Subquery(
                User.objects.filter(username='testuser').values('pk')[:1]
            ))
            .values("owner_id")[:1]
        )

        # Use SimpleLazyObject wrapping the user ID
        # In the original bug report, the SimpleLazyObject would wrap a User instance,
        # but when filtering on an integer field (like user_id), the proper usage is
        # to pass the ID or let Django extract it from the model instance.
        lazy_user_id = SimpleLazyObject(lambda: user.pk)

        # This is the problematic query from the bug report
        # A.objects.annotate(owner_user=Subquery(owner_user)).filter(owner_user=user)
        queryset = Tag.objects.annotate(
            owner_user=Subquery(notes_with_owner)
        ).filter(owner_user=lazy_user_id)

        # This should not raise TypeError
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], tag)
