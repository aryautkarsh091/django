"""
Tests for ForeignKey validation with custom managers.
Regression test for issue where ForeignKey.validate() used _default_manager
instead of _base_manager, causing validation to fail when the default manager
filters out some objects.
"""
from django import forms
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Article, FavoriteArticle


class ForeignKeyValidationTests(TestCase):
    """Test ForeignKey validation uses base manager."""

    def test_foreignkey_validation_uses_base_manager(self):
        """
        ForeignKey.validate() should use the base manager instead of the
        default manager to allow validation of all instances, including those
        filtered out by custom managers.
        """
        # Create an archived article (excluded by default manager)
        archived_article = Article.objects.create(title='Archived', archived=True)
        # Verify that the default manager excludes archived articles
        self.assertFalse(Article.objects.filter(pk=archived_article.pk).exists())
        # Verify that the base manager includes archived articles
        self.assertTrue(Article._base_manager.filter(pk=archived_article.pk).exists())

        # Create a FavoriteArticle instance pointing to the archived article
        favorite = FavoriteArticle(article=archived_article)

        # This should NOT raise ValidationError because validate() uses _base_manager
        favorite.full_clean()  # full_clean() calls field validation

        # The instance should save successfully
        favorite.save()
        self.assertEqual(favorite.article, archived_article)

    def test_foreignkey_validation_with_non_archived_article(self):
        """ForeignKey validation should still work for non-archived articles."""
        # Create a non-archived article (included by default manager)
        article = Article.objects.create(title='Active', archived=False)

        # Verify it's in the default manager
        self.assertTrue(Article.objects.filter(pk=article.pk).exists())

        # Create a FavoriteArticle instance pointing to the active article
        favorite = FavoriteArticle(article=article)

        # This should not raise ValidationError
        favorite.full_clean()
        favorite.save()
        self.assertEqual(favorite.article, article)

    def test_foreignkey_validation_with_invalid_id(self):
        """ForeignKey validation should still fail for non-existent articles."""
        # Try to create a FavoriteArticle with a non-existent article ID
        favorite = FavoriteArticle(article_id=99999)

        # This should raise ValidationError
        with self.assertRaises(ValidationError) as cm:
            favorite.full_clean()

        # Check the error is for the article field
        self.assertIn('article', cm.exception.error_dict)

    def test_modelform_with_archived_article(self):
        """
        ModelForm should be able to validate archived articles when using
        a custom queryset with the base manager.
        """
        # Create an archived article
        archived_article = Article.objects.create(title='Archived', archived=True)

        # Create a form class that uses base manager
        class FavoriteArticleForm(forms.ModelForm):
            class Meta:
                model = FavoriteArticle
                fields = '__all__'

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Use base manager to allow archived articles
                self.fields['article'].queryset = Article._base_manager.all()

        # Create form with archived article
        form_data = {'article': archived_article.pk}
        form = FavoriteArticleForm(data=form_data)

        # The form should be valid since we're using the base manager in queryset
        # and validate() now uses base manager too
        self.assertTrue(form.is_valid(), form.errors)

        # Save the form
        favorite = form.save()
        self.assertEqual(favorite.article, archived_article)

    def test_modelform_with_default_queryset_archived_article(self):
        """
        ModelForm with default queryset should still fail for archived articles
        in the choice validation (queryset check), but field validation should pass.
        """
        # Create an archived article
        archived_article = Article.objects.create(title='Archived', archived=True)

        # Create a form class that uses default queryset
        class FavoriteArticleForm(forms.ModelForm):
            class Meta:
                model = FavoriteArticle
                fields = '__all__'

        # Create form with archived article
        form_data = {'article': archived_article.pk}
        form = FavoriteArticleForm(data=form_data)

        # The form should be invalid because the archived article
        # is not in the form field's queryset (which uses the default manager)
        self.assertFalse(form.is_valid())
        self.assertIn('article', form.errors)

    def test_direct_field_validation(self):
        """Test direct field validation with archived article."""
        # Create an archived article
        archived_article = Article.objects.create(title='Archived', archived=True)

        # Get the ForeignKey field
        field = FavoriteArticle._meta.get_field('article')

        # Direct field validation should not raise an error with base manager
        favorite = FavoriteArticle(article=archived_article)
        # This should not raise ValidationError
        field.validate(archived_article.pk, favorite)
