"""
Tests for using SimpleLazyObject in queryset filters, particularly with nested subquery annotations.
Regression test for ticket #XXXXX.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import Tag, Note, NamedCategory


class SimpleLazyObjectQueryTest(TestCase):
    """Tests for SimpleLazyObject usage in querysets."""

    @classmethod
    def setUpTestData(cls):
        """Set up test data."""
        cls.user = User.objects.create_user('testuser', 'test@example.com', 'password')
        cls.category = NamedCategory.objects.create(name='Test Cat')
        cls.tag = Tag.objects.create(name='test-tag', category=cls.category)
        cls.note = Note.objects.create(note='Test note', tag=cls.tag)

    def test_simplelazyobject_with_nested_subquery_annotation(self):
        """
        Test that SimpleLazyObject works with nested subquery annotations.

        This is a regression test for a bug where using a SimpleLazyObject
        (like request.user in Django views) in a filter on a nested subquery
        annotation would fail with:
        TypeError: int() argument must be a string, a bytes-like object or a number, not 'SimpleLazyObject'
        """
        # Create a nested subquery annotation similar to the bug report
        # This mimics: B.objects.filter(a=OuterRef("pk")).annotate(owner_user=Subquery(C.objects.values("owner")))
        owner_subquery = (
            Note.objects.filter(tag=OuterRef("pk"))
            .annotate(category_id=Subquery(NamedCategory.objects.values("id")))
            .values("category_id")
        )

        # Wrap the user in SimpleLazyObject (like request.user)
        lazy_user_id = SimpleLazyObject(lambda: self.category.id)

        # This should not raise TypeError
        queryset = Tag.objects.annotate(
            category_from_note=Subquery(owner_subquery)
        ).filter(category_from_note=lazy_user_id)

        # Verify we can execute the query
        list(queryset)

    def test_simplelazyobject_direct_filter(self):
        """Test that SimpleLazyObject works in direct foreign key filters."""
        lazy_category = SimpleLazyObject(lambda: self.category)

        # This should work
        tags = Tag.objects.filter(category=lazy_category)
        self.assertEqual(tags.count(), 1)
        self.assertEqual(tags.first(), self.tag)

    def test_simplelazyobject_with_pk_filter(self):
        """Test that SimpleLazyObject works when filtering by pk."""
        lazy_pk = SimpleLazyObject(lambda: self.tag.pk)

        # This should work
        tag = Tag.objects.get(pk=lazy_pk)
        self.assertEqual(tag, self.tag)

    def test_simplelazyobject_int_conversion(self):
        """Test that SimpleLazyObject can be converted to int."""
        lazy_int = SimpleLazyObject(lambda: 42)
        self.assertEqual(int(lazy_int), 42)

        # Test with actual model pk
        lazy_pk = SimpleLazyObject(lambda: self.tag.pk)
        self.assertEqual(int(lazy_pk), self.tag.pk)
