"""
Tests for ForeignKey.validate() using base manager instead of default manager.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Article, FavoriteArticle


class ForeignKeyValidationTests(TestCase):
    """
    Tests that ForeignKey.validate() uses _base_manager instead of _default_manager.
    This ensures validation works correctly when the related model has a custom
    default manager that filters the queryset.
    """

    def test_foreignkey_validation_uses_base_manager(self):
        """
        ForeignKey validation should use the base manager to avoid issues when
        the default manager filters out valid objects.
        """
        # Create an archived article (only accessible via _base_manager)
        archived_article = Article._base_manager.create(
            title='Archived Article',
            archived=True
        )

        # Create a non-archived article (accessible via default manager)
        active_article = Article.objects.create(
            title='Active Article',
            archived=False
        )

        # Verify the default manager filters out archived articles
        self.assertEqual(Article.objects.count(), 1)
        self.assertEqual(Article._base_manager.count(), 2)

        # Test validation with active article (should pass)
        favorite_active = FavoriteArticle(article=active_article)
        favorite_active.full_clean()  # Should not raise

        # Test validation with archived article (should pass with base manager)
        # This is the key test - with _default_manager this would fail,
        # but with _base_manager it should pass
        favorite_archived = FavoriteArticle(article=archived_article)
        favorite_archived.full_clean()  # Should not raise

    def test_foreignkey_validation_with_pk_value(self):
        """
        ForeignKey validation should work with PK values when using base manager.
        """
        # Create archived article
        archived_article = Article._base_manager.create(
            title='Archived Article',
            archived=True
        )

        # Verify it's filtered out by default manager
        self.assertFalse(Article.objects.filter(pk=archived_article.pk).exists())
        self.assertTrue(Article._base_manager.filter(pk=archived_article.pk).exists())

        # Validate using the PK directly - should pass with base manager
        favorite = FavoriteArticle(article_id=archived_article.pk)
        favorite.full_clean()  # Should not raise

    def test_foreignkey_validation_nonexistent_object(self):
        """
        ForeignKey validation should fail for objects that don't exist in the
        base manager either.
        """
        # Use a non-existent PK
        favorite = FavoriteArticle(article_id=999999)
        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()
        self.assertIn('article', cm.exception.error_dict)
