"""
Tests for ForeignKey.validate() using base manager instead of default manager.

This ensures that ForeignKey validation works correctly even when the default
manager has custom filters that would otherwise exclude valid related objects.
"""
from django import forms
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Article, FavoriteArticle, FavoritePublishedArticle


class ForeignKeyValidateBaseManagerTests(TestCase):
    """
    Test that ForeignKey.validate() uses the base manager instead of the
    default manager, ensuring validation works correctly with custom managers
    that filter querysets.
    """

    def test_foreignkey_validate_with_custom_manager(self):
        """
        ForeignKey.validate() should use _base_manager to validate foreign keys,
        not _default_manager. This ensures that validation works correctly even
        when the default manager filters out certain objects.
        """
        # Create an archived article
        archived_article = Article.objects.create(title="Archived Article", archived=True)

        # Create an active article
        active_article = Article.objects.create(title="Active Article", archived=False)

        # Verify that the custom manager filters out archived articles
        self.assertEqual(Article.objects.count(), 1)  # Only active article
        self.assertEqual(Article._base_manager.count(), 2)  # Both articles

        # Test validation of active article (should work with both managers)
        favorite_active = FavoriteArticle(article=active_article)
        # This should not raise ValidationError
        favorite_active.full_clean()
        favorite_active.save()

        # Test validation of archived article (this is the key test)
        # With _default_manager, this would fail because archived articles are filtered out
        # With _base_manager, this should succeed because it includes all articles
        favorite_archived = FavoriteArticle(article=archived_article)

        # This should NOT raise ValidationError because validate() should use _base_manager
        # If it raises, then the fix is not working
        try:
            favorite_archived.full_clean()
            favorite_archived.save()
        except ValidationError as e:
            self.fail(
                f"ForeignKey validation failed for archived article. "
                f"This indicates that _default_manager is being used instead of _base_manager. "
                f"Error: {e}"
            )

    def test_foreignkey_validate_with_custom_manager_in_form(self):
        """
        Test the scenario described in the issue: A ModelForm that explicitly
        sets the queryset to include archived articles should work correctly
        with ForeignKey validation.
        """

        class FavoriteArticleForm(forms.ModelForm):
            class Meta:
                model = FavoriteArticle
                fields = '__all__'

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Use the base manager to allow archived articles
                self.fields['article'].queryset = Article._base_manager.all()

        # Create an archived article
        archived_article = Article.objects.create(title="Archived Article", archived=True)

        # Verify that the custom manager filters it out
        self.assertEqual(Article.objects.count(), 0)
        self.assertEqual(Article._base_manager.count(), 1)

        # Test form validation with archived article
        form = FavoriteArticleForm(data={'article': archived_article.pk})

        # The form should be valid because we explicitly set the queryset to include
        # archived articles, and ForeignKey.validate() should use _base_manager
        self.assertTrue(
            form.is_valid(),
            msg=f"Form should be valid when using base manager queryset. Errors: {form.errors}"
        )

    def test_foreignkey_validate_with_nonexistent_object(self):
        """
        Ensure that ForeignKey validation still properly rejects objects that
        don't exist at all, even when using _base_manager.
        """
        # Test validation with a non-existent article ID
        favorite = FavoriteArticle(article_id=99999)

        # This should raise ValidationError because the article doesn't exist
        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()

        # Verify the error is about the article field
        self.assertIn('article', cm.exception.error_dict)

    def test_foreignkey_validate_respects_limit_choices_to(self):
        """
        Ensure that ForeignKey validation still respects limit_choices_to
        when using _base_manager.
        """
        # Create an unpublished article
        unpublished_article = Article.objects.create(
            title="Unpublished",
            published=False,
            archived=False
        )

        # Create a published article
        published_article = Article.objects.create(
            title="Published",
            published=True,
            archived=False
        )

        # Test validation with unpublished article (should fail due to limit_choices_to)
        favorite_unpublished = FavoritePublishedArticle(article=unpublished_article)
        with self.assertRaises(ValidationError) as cm:
            favorite_unpublished.full_clean()
        self.assertIn('article', cm.exception.error_dict)

        # Test validation with published article (should succeed)
        favorite_published = FavoritePublishedArticle(article=published_article)
        favorite_published.full_clean()  # Should not raise
        favorite_published.save()

    def test_foreignkey_validate_with_archived_and_limit_choices(self):
        """
        Test that an archived article that would pass limit_choices_to still
        validates correctly when using _base_manager.
        """
        # Create a published but archived article
        archived_published = Article.objects.create(
            title="Archived but Published",
            archived=True,
            published=True
        )

        # Verify it's filtered out by default manager
        self.assertEqual(Article.objects.filter(pk=archived_published.pk).count(), 0)
        # But exists in base manager
        self.assertEqual(Article._base_manager.filter(pk=archived_published.pk).count(), 1)

        # This should work because:
        # 1. _base_manager includes the archived article
        # 2. The article meets the limit_choices_to criteria (published=True)
        favorite = FavoritePublishedArticle(article=archived_published)
        favorite.full_clean()  # Should not raise
        favorite.save()
