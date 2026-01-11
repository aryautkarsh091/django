"""
Tests for SimpleLazyObject with nested subquery annotations.
Regression test for issue where SimpleLazyObject fails with nested subquery.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Tag, Note, Annotation


class SimpleLazyObjectSubqueryTests(TestCase):
    """
    Tests for SimpleLazyObject with nested subquery annotations.
    """

    @classmethod
    def setUpTestData(cls):
        # Create test user
        cls.user = User.objects.create_user('testuser')

        # Create test data
        cls.tag = Tag.objects.create(name='test_tag')
        cls.note = Note.objects.create(note='test_note', misc='test')
        cls.annotation = Annotation.objects.create(name='test_annotation', tag=cls.tag)
        cls.annotation.notes.add(cls.note)

    def test_simplelazy_object_with_subquery(self):
        """
        Test that SimpleLazyObject works correctly with subquery annotations.
        This is a regression test for the issue where SimpleLazyObject would
        cause a TypeError when used in a filter with nested subquery annotations.
        """
        # Create a nested subquery annotation similar to the bug report
        # We'll use Tag and Note models to simulate the A, B, C structure
        owner_subquery = (
            Annotation.objects.filter(tag=OuterRef("pk"))
            .annotate(note_id=Subquery(Note.objects.values("id")[:1]))
            .values("note_id")
        )

        # Wrap a value in SimpleLazyObject
        lazy_value = SimpleLazyObject(lambda: self.note.id)

        # This should not raise TypeError
        result = Tag.objects.annotate(
            note_id=Subquery(owner_subquery)
        ).filter(note_id=lazy_value)

        # Force evaluation
        list(result)

    def test_simplelazy_object_with_user_subquery(self):
        """
        Test SimpleLazyObject with User model in subquery, matching the
        original bug report more closely.
        """
        # Create a subquery that uses user id
        note_subquery = Note.objects.filter(id=OuterRef("pk")).values("id")

        # Wrap user id in SimpleLazyObject as in the bug report
        lazy_user_id = SimpleLazyObject(lambda: self.user.id)

        # This should not raise TypeError
        result = Note.objects.annotate(
            user_id=Subquery(note_subquery)
        ).filter(user_id=lazy_user_id)

        # Force evaluation
        list(result)

    def test_simplelazy_object_filter_direct(self):
        """
        Test SimpleLazyObject in a simple filter without subquery.
        This should work as it's the base case.
        """
        lazy_id = SimpleLazyObject(lambda: self.note.id)

        # This should work
        result = Note.objects.filter(id=lazy_id)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), self.note)
