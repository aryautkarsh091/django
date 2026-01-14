"""
Test for ForeignKey validation with custom managers.

This test verifies that ForeignKey.validate() uses _base_manager instead of
_default_manager, allowing forms to validate foreign key relationships even
when the related model has a custom default manager that filters the queryset.
"""
from django import forms
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import (
    CustomArticle, FavoriteArticle,
    PublishedArticle, PublishedArticleComment,
)


class ForeignKeyValidationTests(TestCase):
    """Test that ForeignKey.validate() uses the base manager."""

    def test_foreign_key_validation_with_custom_manager(self):
        """
        ForeignKey.validate() should use _base_manager instead of
        _default_manager to allow validation of all related objects,
        not just those returned by the custom default manager.
        """
        # Create an archived article - use _base_manager to bypass custom manager
        archived_article = CustomArticle._base_manager.create(
            title="Archived Article",
            archived=True
        )

        # Create a non-archived article
        active_article = CustomArticle._base_manager.create(
            title="Active Article",
            archived=False
        )

        # Verify that the default manager filters archived articles
        self.assertEqual(CustomArticle.objects.count(), 1)
        self.assertEqual(CustomArticle._base_manager.count(), 2)

        # Test direct field validation with active article (should work)
        field = FavoriteArticle._meta.get_field('article')
        favorite_instance = FavoriteArticle(article_id=active_article.pk)

        # Should not raise ValidationError
        field.validate(active_article.pk, favorite_instance)

        # Test direct field validation with archived article
        # (should work with the fix, would fail without it)
        favorite_instance_archived = FavoriteArticle(article_id=archived_article.pk)

        # Should not raise ValidationError because we're using _base_manager now
        field.validate(archived_article.pk, favorite_instance_archived)

        # Test with a form that allows archived articles
        class FavoriteArticleForm(forms.ModelForm):
            class Meta:
                model = FavoriteArticle
                fields = '__all__'

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Use the base manager to allow archived articles.
                self.fields['article'].queryset = CustomArticle._base_manager.all()

        # Test form with active article (should work)
        form_active = FavoriteArticleForm(data={'article': active_article.pk})
        self.assertTrue(
            form_active.is_valid(),
            f"Form should be valid for active article. Errors: {form_active.errors}"
        )

        # Test form with archived article (should now work with the fix)
        form_archived = FavoriteArticleForm(data={'article': archived_article.pk})
        self.assertTrue(
            form_archived.is_valid(),
            f"Form should be valid for archived article. Errors: {form_archived.errors}"
        )

        # Save the form to ensure it works end-to-end
        favorite = form_archived.save()
        self.assertEqual(favorite.article, archived_article)

    def test_foreign_key_validation_respects_limit_choices_to(self):
        """
        ForeignKey.validate() should still respect limit_choices_to
        when using _base_manager.
        """
        # Create articles with different statuses
        published_article = PublishedArticle._base_manager.create(
            title="Published",
            status="published"
        )
        draft_article = PublishedArticle._base_manager.create(
            title="Draft",
            status="draft"
        )

        # Validate published article (should work)
        field = PublishedArticleComment._meta.get_field('article')
        comment_instance = PublishedArticleComment(
            article_id=published_article.pk,
            text="Test"
        )

        # Should not raise ValidationError
        field.validate(published_article.pk, comment_instance)

        # Validate draft article (should fail due to limit_choices_to)
        with self.assertRaises(ValidationError):
            field.validate(draft_article.pk, comment_instance)
