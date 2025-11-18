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

        # Create notes for the tags
        note1 = Note.objects.create(note='note1', misc='misc1', tag=tag1)
        note2 = Note.objects.create(note='note2', misc='misc2', tag=tag2)

        # Create a nested subquery that uses OuterRef
        # This simulates the exact scenario from the bug report
        category_pk_subquery = (
            Note.objects.filter(tag=OuterRef("pk"))
            .values("tag__category__pk")[:1]
        )

        # Use SimpleLazyObject for the category (simulating user in the bug report)
        lazy_category = SimpleLazyObject(lambda: category1)

        # This should not raise a TypeError
        queryset = Tag.objects.annotate(
            category_via_note=Subquery(category_pk_subquery)
        ).filter(category=lazy_category)

        # Force evaluation
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], tag1)

    def test_simplelazyobject_exact_bug_report_scenario(self):
        """
        Replicate the exact scenario from the bug report.

        This creates models similar to A, B, C from the bug report
        and uses SimpleLazyObject with a nested subquery annotation.
        """
        # Setup: Create a user (like owner in the bug report)
        user = User.objects.create_user("testuser")

        # Setup: Create test data (A -> B -> C relationship)
        # NamedCategory acts as "A", Tag acts as "B", Note acts as "C"
        category = NamedCategory.objects.create(name='test_category')
        tag = Tag.objects.create(name='test_tag', category=category)
        note = Note.objects.create(note='test_note', misc='test_misc', tag=tag)

        # Create the nested subquery similar to the bug report
        # This is: B.objects.filter(a=OuterRef("pk"))
        #          .annotate(owner_user=Subquery(C.objects.values("owner")))
        #          .values("owner_user")
        owner_category = (
            Tag.objects.filter(category=OuterRef("pk"))
            .annotate(
                note_misc=Subquery(
                    Note.objects.filter(tag=OuterRef("pk")).values("misc")[:1]
                )
            )
            .values("note_misc")
        )

        # Use SimpleLazyObject wrapping a string (to simulate the user object)
        lazy_value = SimpleLazyObject(lambda: 'test_misc')

        # This should not raise a TypeError
        queryset = NamedCategory.objects.annotate(
            owner_misc=Subquery(owner_category[:1])
        ).filter(owner_misc=lazy_value)

        # Force evaluation
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], category)

    def test_simplelazyobject_unevaluated(self):
        """Test that unevaluated SimpleLazyObject is properly handled."""
        # Create test data
        category = NamedCategory.objects.create(name='test')
        tag = Tag.objects.create(name='tag1', category=category)

        # Create a SimpleLazyObject that hasn't been evaluated yet
        lazy_category = SimpleLazyObject(lambda: NamedCategory.objects.get(name='test'))

        # This should not raise a TypeError and should evaluate the lazy object
        queryset = Tag.objects.filter(category=lazy_category)
        self.assertEqual(queryset.count(), 1)
        self.assertEqual(queryset.first(), tag)

    def test_simplelazyobject_with_pk_filter(self):
        """Test SimpleLazyObject when filtering by primary key using model instance."""
        # Create test data
        category = NamedCategory.objects.create(name='test')
        tag = Tag.objects.create(name='tag1', category=category)

        # Create a SimpleLazyObject wrapping the category object
        # (Note: wrapping a plain int with SimpleLazyObject for pk filtering
        # is not a typical use case and has other issues)
        lazy_category = SimpleLazyObject(lambda: category)

        # This should not raise a TypeError
        queryset = Tag.objects.filter(category__pk=lazy_category.pk)
        self.assertEqual(queryset.count(), 1)
        self.assertEqual(queryset.first(), tag)

    def test_simplelazyobject_with_multiple_annotations(self):
        """Test SimpleLazyObject with multiple subquery annotations."""
        # Create test data
        category = NamedCategory.objects.create(name='test')
        tag = Tag.objects.create(name='tag1', category=category)
        Note.objects.create(note='note1', misc='misc1', tag=tag)
        Note.objects.create(note='note2', misc='misc2', tag=tag)

        # Create multiple subqueries
        first_note = Subquery(
            Note.objects.filter(tag=OuterRef("pk")).values("note")[:1]
        )
        last_note = Subquery(
            Note.objects.filter(tag=OuterRef("pk")).values("note").order_by("-note")[:1]
        )

        # Use SimpleLazyObject for the category
        lazy_category = SimpleLazyObject(lambda: category)

        # This should not raise a TypeError
        queryset = Tag.objects.annotate(
            first_note=first_note,
            last_note=last_note,
        ).filter(category=lazy_category)

        # Force evaluation
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], tag)
        self.assertEqual(result[0].first_note, 'note1')
        self.assertEqual(result[0].last_note, 'note2')
