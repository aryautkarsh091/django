"""
Test that ForeignKey.validate() uses _base_manager instead of _default_manager.

This allows form validation to work correctly when using custom managers that
filter the queryset (e.g., excluding archived records).
"""
from django import forms
from django.core.exceptions import ValidationError
from django.db import models
from django.test import TestCase


class BlogPostManager(models.Manager):
    """Manager that excludes archived blog posts."""
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(archived=False)


class BlogPost(models.Model):
    """Blog post model with custom manager that filters archived posts."""
    title = models.CharField(max_length=100)
    archived = models.BooleanField(default=False)

    # Custom manager that excludes archived posts by default
    objects = BlogPostManager()

    class Meta:
        app_label = 'validation'


class FavoriteBlogPost(models.Model):
    """Model with ForeignKey to BlogPost."""
    blog_post = models.ForeignKey(BlogPost, on_delete=models.CASCADE)

    class Meta:
        app_label = 'validation'


class FavoriteBlogPostWithLimit(models.Model):
    """Model with ForeignKey to BlogPost with limit_choices_to."""
    blog_post = models.ForeignKey(
        BlogPost,
        on_delete=models.CASCADE,
        limit_choices_to={'archived': False}
    )

    class Meta:
        app_label = 'validation'


class ForeignKeyBaseManagerValidationTests(TestCase):
    """Test that ForeignKey validation uses base manager."""

    def test_foreignkey_validate_with_custom_default_manager(self):
        """
        ForeignKey.validate() should use _base_manager instead of
        _default_manager, allowing validation of objects filtered out by
        custom managers.
        """
        # Create a blog post
        post = BlogPost._base_manager.create(title='Test Post', archived=False)

        # Archive it
        post.archived = True
        post.save()

        # Verify that the post is not in the default manager
        self.assertFalse(BlogPost.objects.filter(pk=post.pk).exists())

        # But it should be in the base manager
        self.assertTrue(BlogPost._base_manager.filter(pk=post.pk).exists())

        # Now test validation with archived post
        favorite = FavoriteBlogPost(blog_post_id=post.pk)

        # This should NOT raise a ValidationError because validate() should
        # use _base_manager which includes archived posts
        try:
            favorite.full_clean()
        except ValidationError as e:
            self.fail(
                f"ForeignKey validation should use _base_manager. "
                f"Validation failed with: {e}"
            )

    def test_foreignkey_form_validation_with_custom_queryset(self):
        """
        Test that form validation works when using a custom queryset that
        includes objects filtered out by the default manager.
        """
        class FavoriteBlogPostForm(forms.ModelForm):
            class Meta:
                model = FavoriteBlogPost
                fields = '__all__'

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Allow archived posts in the form
                self.fields['blog_post'].queryset = BlogPost._base_manager.all()

        # Create an archived post
        post = BlogPost._base_manager.create(title='Archived Post', archived=True)

        # Verify it's not in default manager
        self.assertFalse(BlogPost.objects.filter(pk=post.pk).exists())

        # The form should validate successfully with archived post
        form_data = {'blog_post': post.pk}
        form = FavoriteBlogPostForm(data=form_data)

        self.assertTrue(
            form.is_valid(),
            f"Form should be valid when using _base_manager queryset. "
            f"Errors: {form.errors}"
        )

    def test_validate_still_respects_limit_choices_to(self):
        """
        Ensure that using _base_manager doesn't bypass limit_choices_to
        constraints.
        """
        # Create post with archived=True (not allowed by limit_choices_to)
        post = BlogPost._base_manager.create(title='Test', archived=True)

        # Validation should fail due to limit_choices_to
        favorite = FavoriteBlogPostWithLimit(blog_post_id=post.pk)
        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()

        self.assertIn('blog_post', cm.exception.error_dict)

    def test_non_archived_post_validates_successfully(self):
        """
        Test that non-archived posts still validate correctly.
        """
        # Create a non-archived post
        post = BlogPost.objects.create(title='Active Post', archived=False)

        # This should validate successfully
        favorite = FavoriteBlogPost(blog_post_id=post.pk)
        self.assertIsNone(favorite.full_clean())

    def test_invalid_foreign_key_still_raises_error(self):
        """
        Test that invalid foreign key values still raise ValidationError.
        """
        # Try to create a favorite with non-existent post
        favorite = FavoriteBlogPost(blog_post_id=99999)

        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()

        self.assertIn('blog_post', cm.exception.error_dict)
