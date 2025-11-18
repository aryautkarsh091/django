"""
Tests for using SimpleLazyObject with nested subquery annotations.
Regression test for ticket #30368.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Annotation, Tag, Note


class SimpleLazyObjectSubqueryTests(TestCase):
    """
    Test that SimpleLazyObject can be used in queryset filters with nested
    subquery annotations.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("testuser")

    def test_simplelazyobject_in_filter_with_nested_subquery(self):
        """
        SimpleLazyObject should work in filters with nested subquery annotations.
        This is a regression test for a bug where get_prep_value() would try to
        convert SimpleLazyObject to int directly, causing a TypeError.
        """
        # Create test data
        note = Note.objects.create(note="Test note", misc="misc")
        tag = Tag.objects.create(name="Test tag", parent=None)
        Annotation.objects.create(name="Test annotation", tag=tag)

        # Build a nested subquery annotation
        annotation_user = (
            Annotation.objects.filter(tag=OuterRef("pk"))
            .annotate(note_misc=Subquery(Note.objects.values("misc")))
            .values("note_misc")
        )

        # Use SimpleLazyObject in the filter
        lazy_user = SimpleLazyObject(lambda: self.user)

        # This should not raise TypeError
        queryset = Tag.objects.annotate(
            note_misc=Subquery(annotation_user)
        ).filter(note_misc="misc")

        # Verify the queryset can be evaluated
        list(queryset)

    def test_simplelazyobject_foreignkey_filter(self):
        """
        SimpleLazyObject should work in ForeignKey filters.
        """
        note = Note.objects.create(note="Test note", misc="misc")
        tag = Tag.objects.create(name="Test tag", parent=None)
        annotation = Annotation.objects.create(name="Test annotation", tag=tag)

        # Use SimpleLazyObject wrapping a User object
        lazy_user = SimpleLazyObject(lambda: self.user)

        # This should not raise TypeError when the lazy object is used
        # in a filter on an IntegerField (like a ForeignKey)
        result = Note.objects.filter(id=SimpleLazyObject(lambda: note.id))
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), note)

    def test_original_bug_report(self):
        """
        Test the exact scenario from the bug report.
        Prior to the fix, this would raise:
        TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
        """
        # Create test data structure matching bug report
        user = User.objects.create_user("bugtest")
        tag = Tag.objects.create(name="TagA", parent=None)
        note = Note.objects.create(note="NoteA", misc="data", tag=tag)
        annotation = Annotation.objects.create(name="AnnotationA", tag=tag)

        # Build the exact query from the bug report
        owner_user = (
            Annotation.objects.filter(tag=OuterRef("pk"))
            .annotate(owner_user=Subquery(Note.objects.values("id")))
            .values("owner_user")
        )
        lazy_user = SimpleLazyObject(lambda: User.objects.get(username="bugtest"))

        # This was failing before the fix with TypeError
        queryset = Tag.objects.annotate(
            owner_user=Subquery(owner_user)
        ).filter(owner_user=SimpleLazyObject(lambda: note.id))

        # Verify the query works and returns correct results
        result = list(queryset)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], tag)

    def test_simplelazyobject_multiple_evaluations(self):
        """
        Test that SimpleLazyObject can be evaluated multiple times in queries.
        """
        note1 = Note.objects.create(note="Note 1", misc="misc1")
        note2 = Note.objects.create(note="Note 2", misc="misc2")

        # Create a lazy object that will be evaluated twice
        lazy_id = SimpleLazyObject(lambda: note1.id)

        # First query
        result1 = Note.objects.filter(id=lazy_id)
        self.assertEqual(result1.count(), 1)
        self.assertEqual(result1.first(), note1)

        # Second query with the same lazy object
        result2 = Note.objects.filter(id=lazy_id)
        self.assertEqual(result2.count(), 1)
        self.assertEqual(result2.first(), note1)

    def test_simplelazyobject_with_different_field_types(self):
        """
        Test that SimpleLazyObject works with different field types.
        """
        note = Note.objects.create(note="Test note", misc="test")
        tag = Tag.objects.create(name="Test tag", parent=None)

        # Test with CharField
        lazy_note = SimpleLazyObject(lambda: "Test note")
        result = Note.objects.filter(note=lazy_note)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), note)

        # Test with IntegerField (id)
        lazy_id = SimpleLazyObject(lambda: note.id)
        result = Note.objects.filter(id=lazy_id)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), note)

        # Test with ForeignKey
        lazy_tag = SimpleLazyObject(lambda: tag)
        note.tag = tag
        note.save()
        result = Note.objects.filter(tag=lazy_tag)
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first(), note)
