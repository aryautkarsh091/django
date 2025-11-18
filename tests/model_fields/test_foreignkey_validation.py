"""
Test ForeignKey validation with custom managers.

This test verifies that ForeignKey.validate() uses the base manager
instead of the default manager, allowing forms to validate against
all instances including those filtered out by custom managers.
"""
from django.core.exceptions import ValidationError
from django.db import models
from django.test import TestCase


class ArticleManager(models.Manager):
    """Manager that filters out archived articles."""
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(archived=False)


class Article(models.Model):
    """Article model with a custom manager that excludes archived articles."""
    title = models.CharField(max_length=100)
    archived = models.BooleanField(default=False)

    # Don't include archived articles by default.
    objects = ArticleManager()

    class Meta:
        app_label = 'model_fields'


class FavoriteArticle(models.Model):
    """Model with a ForeignKey to Article."""
    article = models.ForeignKey(Article, on_delete=models.CASCADE)

    class Meta:
        app_label = 'model_fields'


class ForeignKeyValidationTests(TestCase):
    """Test ForeignKey validation with custom managers."""

    def test_validate_with_base_manager(self):
        """
        ForeignKey.validate() should use _base_manager to validate,
        allowing validation of instances filtered by custom managers.
        """
        # Create an archived article
        archived_article = Article.objects.create(
            title='Archived Article',
            archived=True
        )

        # The archived article should not be in the default manager
        self.assertEqual(Article.objects.count(), 0)

        # But it should be in the base manager
        self.assertEqual(Article._base_manager.count(), 1)

        # Create a FavoriteArticle instance pointing to the archived article
        favorite = FavoriteArticle(article=archived_article)

        # Get the ForeignKey field
        fk_field = FavoriteArticle._meta.get_field('article')

        # Validate the foreign key - this should NOT raise ValidationError
        # because we're validating against the base manager which includes
        # all articles, even archived ones
        try:
            fk_field.validate(archived_article.pk, favorite)
        except ValidationError as e:
            self.fail(
                f"ForeignKey validation failed for archived article. "
                f"This indicates validate() is using _default_manager "
                f"instead of _base_manager. Error: {e}"
            )

    def test_validate_nonexistent_instance(self):
        """
        ForeignKey.validate() should still raise ValidationError
        for instances that don't exist at all.
        """
        # Create a FavoriteArticle instance with a non-existent article
        favorite = FavoriteArticle(article_id=99999)

        # Get the ForeignKey field
        fk_field = FavoriteArticle._meta.get_field('article')

        # Validate the foreign key - this should raise ValidationError
        with self.assertRaises(ValidationError):
            fk_field.validate(99999, favorite)
