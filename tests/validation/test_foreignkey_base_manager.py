"""
Tests for ForeignKey validation using _base_manager instead of _default_manager.

This ensures that ForeignKey.validate() properly validates against all objects
using the base manager, not just those visible through the default manager.
This is particularly important when the default manager filters out certain
objects (e.g., archived items) but those objects should still be valid
foreign key references.
"""
from django import forms
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import (
    BlogPost, FavoriteBlogPost, NewsItem, FavoritePublishedNewsItem
)


class ForeignKeyBaseManagerValidationTests(TestCase):
    """Test that ForeignKey validation uses _base_manager instead of _default_manager."""

    def test_validate_with_archived_post_via_base_manager(self):
        """
        Test that validation succeeds for archived posts when using base manager.

        This tests the fix where ForeignKey.validate() should use _base_manager
        instead of _default_manager, allowing archived posts to be valid
        foreign key references even though they're filtered out by the default manager.
        """
        # Create an active post
        active_post = BlogPost.objects.create(
            title="Active Post",
            archived=False
        )

        # Create an archived post directly using _base_manager
        archived_post = BlogPost._base_manager.create(
            title="Archived Post",
            archived=True
        )

        # Verify that the default manager doesn't return the archived post
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertIn(active_post, BlogPost.objects.all())
        self.assertNotIn(archived_post, BlogPost.objects.all())

        # But the base manager should return both
        self.assertEqual(BlogPost._base_manager.count(), 2)

        # Create a FavoriteBlogPost pointing to the archived post
        fav = FavoriteBlogPost(post=archived_post)

        # This should NOT raise a ValidationError because validate()
        # should use _base_manager which includes archived posts
        try:
            fav.full_clean()
        except ValidationError as e:
            self.fail(
                f"Validation should succeed with archived post using _base_manager. "
                f"Got error: {e}"
            )

        # Should be able to save without issues
        fav.save()
        self.assertEqual(FavoriteBlogPost.objects.count(), 1)

    def test_validate_with_active_post(self):
        """Test that validation still works for posts visible through default manager."""
        # Create an active post
        active_post = BlogPost.objects.create(
            title="Active Post",
            archived=False
        )

        # Create a FavoriteBlogPost pointing to the active post
        fav = FavoriteBlogPost(post=active_post)

        # This should pass validation
        fav.full_clean()
        fav.save()
        self.assertEqual(FavoriteBlogPost.objects.count(), 1)

    def test_validate_with_nonexistent_post_still_fails(self):
        """Test that validation still fails for truly nonexistent objects."""
        # Try to create a FavoriteBlogPost with a non-existent post ID
        fav = FavoriteBlogPost(post_id=99999)

        # This SHOULD raise a ValidationError
        with self.assertRaises(ValidationError) as cm:
            fav.full_clean()

        # Check that the error is for the post field
        self.assertIn('post', cm.exception.error_dict)

    def test_form_with_archived_post_validates(self):
        """
        Test that ModelForm validation works with archived posts
        when the form queryset uses _base_manager.
        """
        # Create an archived post
        archived_post = BlogPost._base_manager.create(
            title="Archived Post",
            archived=True
        )

        # Create a form that uses base manager for the post field
        class FavoriteBlogPostForm(forms.ModelForm):
            class Meta:
                model = FavoriteBlogPost
                fields = '__all__'

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Use the base manager instead of the default manager
                # to allow archived posts
                self.fields['post'].queryset = BlogPost._base_manager.all()

        # Create form data with the archived post
        form = FavoriteBlogPostForm(data={'post': archived_post.pk})

        # Form should be valid because we're using base manager
        # and ForeignKey.validate() now uses _base_manager
        self.assertTrue(
            form.is_valid(),
            f"Form should be valid with archived post. Errors: {form.errors}"
        )

        # Should be able to save
        fav = form.save()
        self.assertEqual(fav.post_id, archived_post.pk)

    def test_direct_field_validate_with_archived_post(self):
        """Test calling validate() directly on the ForeignKey field."""
        # Create an archived post
        archived_post = BlogPost._base_manager.create(
            title="Archived Post",
            archived=True
        )

        # Get the ForeignKey field
        field = FavoriteBlogPost._meta.get_field('post')

        # Create a FavoriteBlogPost instance (not saved)
        fav = FavoriteBlogPost(post=archived_post)

        # Call validate directly on the field - should not raise
        try:
            field.validate(archived_post.pk, fav)
        except ValidationError as e:
            self.fail(
                f"Field validation should succeed with archived post using _base_manager. "
                f"Got error: {e}"
            )


class ForeignKeyWithLimitChoicesToTests(TestCase):
    """Test that ForeignKey validation with limit_choices_to still works correctly."""

    def test_validate_respects_limit_choices_to(self):
        """
        Test that validation still respects limit_choices_to even with _base_manager.

        This ensures that while we use _base_manager for the initial queryset,
        the limit_choices_to filter is still applied correctly.
        """
        # Create an archived but published news item
        archived_published = NewsItem._base_manager.create(
            title="Archived Published News",
            archived=True,
            published=True
        )

        # Create an archived and unpublished news item
        archived_unpublished = NewsItem._base_manager.create(
            title="Archived Unpublished News",
            archived=True,
            published=False
        )

        # Try with the archived but published news item - should succeed
        # because it matches limit_choices_to={'published': True}
        fav1 = FavoritePublishedNewsItem(news_item=archived_published)
        fav1.full_clean()  # Should not raise
        fav1.save()

        # Try with the archived and unpublished news item - should fail
        # because it doesn't match limit_choices_to={'published': True}
        fav2 = FavoritePublishedNewsItem(news_item=archived_unpublished)
        with self.assertRaises(ValidationError) as cm:
            fav2.full_clean()

        self.assertIn('news_item', cm.exception.error_dict)

    def test_active_unpublished_item_fails_validation(self):
        """Test that an active but unpublished news item fails validation."""
        # Create an active but unpublished news item
        active_unpublished = NewsItem.objects.create(
            title="Active Unpublished News",
            archived=False,
            published=False
        )

        # Should fail validation due to limit_choices_to
        fav = FavoritePublishedNewsItem(news_item=active_unpublished)
        with self.assertRaises(ValidationError) as cm:
            fav.full_clean()

        self.assertIn('news_item', cm.exception.error_dict)
