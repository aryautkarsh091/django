"""
Tests for SimpleLazyObject usage in querysets with nested subquery annotations.
"""
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Tag, Note, Number


class SimpleLazyObjectTests(TestCase):
    """Tests for SimpleLazyObject in queryset filters."""

    @classmethod
    def setUpTestData(cls):
        cls.num1 = Number.objects.create(num=1, other_num=10)
        cls.num2 = Number.objects.create(num=2, other_num=20)

        cls.tag1 = Tag.objects.create(name='Tag 1')
        cls.tag2 = Tag.objects.create(name='Tag 2', parent=cls.tag1)

        cls.note1 = Note.objects.create(note='Note 1', misc='foo', tag=cls.tag1)
        cls.note2 = Note.objects.create(note='Note 2', misc='bar', tag=cls.tag2)

    def test_simplelazyobject_in_basic_filter(self):
        """Test that SimpleLazyObject works in basic filters."""
        # Create a SimpleLazyObject wrapping a Number instance
        lazy_num = SimpleLazyObject(lambda: self.num1)

        # This should not raise TypeError
        result = Number.objects.filter(pk=lazy_num.pk)
        self.assertEqual(list(result), [self.num1])

    def test_simplelazyobject_with_nested_subquery(self):
        """Test that SimpleLazyObject works with nested subquery annotations."""
        # Create a nested subquery that references another subquery
        inner_subquery = (
            Note.objects.filter(tag=OuterRef('pk'))
            .values('tag')[:1]
        )

        # Use SimpleLazyObject in the filter - this wraps the tag's pk (an integer)
        lazy_tag_id = SimpleLazyObject(lambda: self.tag1.pk)

        # This should not raise TypeError: int() argument must be a string,
        # a bytes-like object or a number, not 'SimpleLazyObject'
        result = Tag.objects.annotate(
            first_note_tag=Subquery(inner_subquery)
        ).filter(first_note_tag=lazy_tag_id)

        # Force evaluation
        list(result)

    def test_simplelazyobject_with_foreignkey_lookup(self):
        """Test SimpleLazyObject in ForeignKey lookups."""
        lazy_tag = SimpleLazyObject(lambda: self.tag1)

        # This should work without raising TypeError
        result = Note.objects.filter(tag=lazy_tag)
        self.assertEqual(list(result), [self.note1])

    def test_simplelazyobject_with_id_field(self):
        """Test SimpleLazyObject with id field lookups."""
        lazy_num_id = SimpleLazyObject(lambda: self.num1.id)

        # This should work
        result = Number.objects.filter(id=lazy_num_id)
        self.assertEqual(list(result), [self.num1])
