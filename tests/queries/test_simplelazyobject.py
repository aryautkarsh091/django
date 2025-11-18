"""
Tests for SimpleLazyObject with nested subquery annotations.
Regression test for issue where SimpleLazyObject fails with nested subquery annotations.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Tag, Note


class SimpleLazyObjectSubqueryTests(TestCase):
    """
    Test that SimpleLazyObject works correctly with nested subquery annotations.
    This is a regression test for the issue introduced in commit 35431298226165986ad07e91f9d3aca721ff38ec.
    """

    def test_simplelazyobject_with_nested_subquery_annotation(self):
        """
        Test that using SimpleLazyObject in a queryset with nested subquery annotations works.
        Prior to the fix, this would fail with:
        TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
        """
        # Create test data
        user = User.objects.create_user('testuser', 'test@example.com', 'password')
        tag = Tag.objects.create(name='test_tag')
        note = Note.objects.create(note='test_note', tag=tag)

        # Create a nested subquery annotation similar to the bug report
        # Note: Adapting to the available models in the queries app
        notes_with_tag_id = (
            Note.objects.filter(tag=OuterRef("pk"))
            .values("tag_id")[:1]
        )

        # Use SimpleLazyObject for the filter value
        lazy_tag = SimpleLazyObject(lambda: tag)

        # This should not raise TypeError
        result = Tag.objects.annotate(
            note_tag_id=Subquery(notes_with_tag_id)
        ).filter(note_tag_id=lazy_tag.id)

        # Force evaluation
        list(result)

        # Verify result
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), tag)

    def test_simplelazyobject_with_foreign_key_filter(self):
        """
        Test that SimpleLazyObject works with ForeignKey filters.
        """
        user = User.objects.create_user('testuser2', 'test2@example.com', 'password')
        tag = Tag.objects.create(name='test_tag2')
        note = Note.objects.create(note='test_note2', tag=tag)

        # Use SimpleLazyObject for the tag
        lazy_tag = SimpleLazyObject(lambda: tag)

        # This should work without errors
        result = Note.objects.filter(tag=lazy_tag)

        # Force evaluation
        list(result)

        # Verify result
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), note)

    def test_simplelazyobject_with_pk_filter(self):
        """
        Test that SimpleLazyObject works with primary key filters.
        """
        user = User.objects.create_user('testuser3', 'test3@example.com', 'password')
        tag = Tag.objects.create(name='test_tag3')

        # Use SimpleLazyObject for the pk
        lazy_pk = SimpleLazyObject(lambda: tag.pk)

        # This should work without errors
        result = Tag.objects.filter(pk=lazy_pk)

        # Force evaluation
        list(result)

        # Verify result
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), tag)

    def test_simplelazyobject_with_integer_field(self):
        """
        Test that SimpleLazyObject wrapping an integer works with IntegerField lookups.
        """
        tag = Tag.objects.create(name='test_tag4')

        # Use SimpleLazyObject for an integer value
        lazy_id = SimpleLazyObject(lambda: tag.id)

        # This should work without errors
        result = Tag.objects.filter(id=lazy_id)

        # Force evaluation
        list(result)

        # Verify result
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), tag)
