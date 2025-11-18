"""
Tests for ForeignKey validation using base manager instead of default manager.
Ref: https://code.djangoproject.com/ticket/XXXXX
"""
from django import forms
from django.core.exceptions import ValidationError
from django.db import models
from django.test import TestCase


class BlogPostManager(models.Manager):
    """Custom manager that filters out archived blog posts."""
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(archived=False)


class BlogPost(models.Model):
    """BlogPost model with custom manager that excludes archived posts."""
    title = models.CharField(max_length=100)
    archived = models.BooleanField(default=False)

    # Don't include archived posts by default
    objects = BlogPostManager()

    class Meta:
        app_label = 'validation'


class FavoriteBlogPost(models.Model):
    """Model referencing BlogPost."""
    blog_post = models.ForeignKey(BlogPost, on_delete=models.CASCADE)

    class Meta:
        app_label = 'validation'


class FavoriteBlogPostForm(forms.ModelForm):
    """Form that allows selecting archived blog posts."""
    class Meta:
        model = FavoriteBlogPost
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Use the base manager to allow archived blog posts
        self.fields['blog_post'].queryset = BlogPost._base_manager.all()


class ForeignKeyBaseManagerValidationTests(TestCase):
    """Tests for ForeignKey validation using base manager."""

    databases = '__all__'

    def setUp(self):
        """Create test data."""
        self.active_post = BlogPost.objects.create(title='Active Post', archived=False)
        # Create archived post using _base_manager to bypass the default manager
        self.archived_post = BlogPost._base_manager.create(title='Archived Post', archived=True)

    def test_active_post_in_default_manager(self):
        """Active posts should be in the default manager queryset."""
        self.assertTrue(BlogPost.objects.filter(pk=self.active_post.pk).exists())

    def test_archived_post_not_in_default_manager(self):
        """Archived posts should NOT be in the default manager queryset."""
        self.assertFalse(BlogPost.objects.filter(pk=self.archived_post.pk).exists())

    def test_archived_post_in_base_manager(self):
        """Archived posts should be in the base manager queryset."""
        self.assertTrue(BlogPost._base_manager.filter(pk=self.archived_post.pk).exists())

    def test_foreignkey_validates_with_active_post(self):
        """ForeignKey should validate successfully with an active post."""
        favorite = FavoriteBlogPost(blog_post=self.active_post)
        # This should not raise any ValidationError
        favorite.full_clean()
        favorite.save()

    def test_foreignkey_validates_with_archived_post(self):
        """
        ForeignKey should validate successfully with an archived post.

        This test verifies the fix for the issue where ForeignKey.validate()
        was using _default_manager instead of _base_manager.

        Before the fix, this would fail with:
        ValidationError: "blog_post instance with id X does not exist."

        After the fix, it should pass because _base_manager includes all objects.
        """
        favorite = FavoriteBlogPost(blog_post=self.archived_post)
        # This should not raise ValidationError
        try:
            favorite.full_clean()
            favorite.save()
        except ValidationError as e:
            self.fail(f"ForeignKey validation should succeed with archived post. Got error: {e}")

    def test_foreignkey_validates_with_archived_post_id(self):
        """
        ForeignKey should validate successfully when setting archived post by ID.

        This is the core scenario from the bug report.
        """
        favorite = FavoriteBlogPost(blog_post_id=self.archived_post.pk)
        # This should not raise ValidationError
        try:
            favorite.full_clean()
            favorite.save()
        except ValidationError as e:
            self.fail(f"ForeignKey validation should succeed with archived post ID. Got error: {e}")

    def test_form_with_archived_post(self):
        """
        ModelForm should validate when selecting an archived post.

        This tests the exact scenario described in the bug report where a form
        uses _base_manager for the queryset but validation fails.
        """
        form = FavoriteBlogPostForm(data={'blog_post': self.archived_post.pk})
        self.assertTrue(
            form.is_valid(),
            f"Form should be valid when selecting archived post. Errors: {form.errors}"
        )

    def test_foreignkey_validates_with_nonexistent_post(self):
        """ForeignKey should still fail validation for truly non-existent posts."""
        nonexistent_id = 999999
        favorite = FavoriteBlogPost(blog_post_id=nonexistent_id)

        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()

        # Check that the error is for the blog_post field
        self.assertIn('blog_post', cm.exception.message_dict)

    def test_foreignkey_respects_limit_choices_to(self):
        """
        ForeignKey validation should still respect limit_choices_to.

        This ensures the fix doesn't break existing limit_choices_to functionality.
        """
        # Create a model with limit_choices_to for this test
        class RestrictedFavorite(models.Model):
            blog_post = models.ForeignKey(
                BlogPost,
                on_delete=models.CASCADE,
                limit_choices_to={'archived': False}
            )

            class Meta:
                app_label = 'validation'

        # Active post should validate (within limit_choices_to)
        favorite = RestrictedFavorite(blog_post=self.active_post)
        favorite.full_clean()  # Should not raise

        # Archived post should fail (outside limit_choices_to)
        favorite = RestrictedFavorite(blog_post=self.archived_post)
        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()
        self.assertIn('blog_post', cm.exception.message_dict)
