"""
Test ForeignKey validation with custom managers.
"""
from django.core.exceptions import ValidationError
from django.db import connection, models
from django.test import TestCase, TransactionTestCase
from django.test.utils import isolate_apps


@isolate_apps('model_fields')
class ForeignKeyValidationWithCustomManagerTests(TransactionTestCase):
    """
    Tests that ForeignKey.validate() uses _base_manager instead of _default_manager.
    This allows validation against objects that are filtered out by custom default managers.
    """

    available_apps = ['model_fields']

    def test_foreignkey_validate_with_custom_manager(self):
        """
        ForeignKey validation should use _base_manager to validate, not _default_manager.

        This ensures that when a form explicitly sets a queryset using the base manager
        to allow selecting archived/inactive objects, the validation doesn't fail when
        the default manager excludes those objects.
        """
        # Create models with a custom manager that filters out archived articles
        class ArticleManager(models.Manager):
            def get_queryset(self):
                qs = super().get_queryset()
                return qs.filter(archived=False)

        class Article(models.Model):
            title = models.CharField(max_length=100)
            archived = models.BooleanField(default=False)
            # Don't include archived articles by default
            objects = ArticleManager()

            class Meta:
                app_label = 'model_fields'

        class FavoriteArticle(models.Model):
            article = models.ForeignKey(Article, on_delete=models.CASCADE)

            class Meta:
                app_label = 'model_fields'

        # Create the tables
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(Article)
            schema_editor.create_model(FavoriteArticle)

        try:
            # Use _base_manager.create to bypass the custom manager
            archived_article = Article._base_manager.create(
                title='Archived Article',
                archived=True
            )

            # The article should not be visible through the default manager
            self.assertEqual(Article.objects.count(), 0)

            # But should be visible through the base manager
            self.assertEqual(Article._base_manager.count(), 1)

            # Create a FavoriteArticle instance
            favorite = FavoriteArticle(article=archived_article)

            # Get the article field
            article_field = FavoriteArticle._meta.get_field('article')

            # Validation should succeed because ForeignKey.validate()
            # should use _base_manager, not _default_manager
            try:
                article_field.validate(archived_article.pk, favorite)
            except ValidationError as e:
                self.fail(
                    f"ForeignKey validation failed for archived article: {e}. "
                    "This indicates validate() is using _default_manager instead of _base_manager."
                )

        finally:
            # Clean up the tables
            with connection.schema_editor() as schema_editor:
                schema_editor.delete_model(FavoriteArticle)
                schema_editor.delete_model(Article)

    def test_foreignkey_validate_with_limit_choices_to(self):
        """
        ForeignKey validation should still respect limit_choices_to filters
        when using _base_manager.
        """
        class Article(models.Model):
            title = models.CharField(max_length=100)
            archived = models.BooleanField(default=False)

            class Meta:
                app_label = 'model_fields'

        class FavoriteArticle(models.Model):
            article = models.ForeignKey(
                Article,
                on_delete=models.CASCADE,
                limit_choices_to={'archived': False}
            )

            class Meta:
                app_label = 'model_fields'

        # Create the tables
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(Article)
            schema_editor.create_model(FavoriteArticle)

        try:
            # Create an archived article
            archived_article = Article.objects.create(
                title='Archived Article',
                archived=True
            )

            # Create a FavoriteArticle instance
            favorite = FavoriteArticle(article=archived_article)

            # Get the article field
            article_field = FavoriteArticle._meta.get_field('article')

            # Validation should fail because limit_choices_to restricts to non-archived
            with self.assertRaises(ValidationError) as cm:
                article_field.validate(archived_article.pk, favorite)

            self.assertIn('does not exist', str(cm.exception))

        finally:
            # Clean up the tables
            with connection.schema_editor() as schema_editor:
                schema_editor.delete_model(FavoriteArticle)
                schema_editor.delete_model(Article)

    def test_foreignkey_validate_respects_base_manager_filters(self):
        """
        When using _base_manager, validation should succeed for any object
        that exists in the database, regardless of default manager filters.
        """
        class ArticleManager(models.Manager):
            def get_queryset(self):
                # Only return articles with titles starting with 'Public'
                return super().get_queryset().filter(title__startswith='Public')

        class Article(models.Model):
            title = models.CharField(max_length=100)

            objects = ArticleManager()

            class Meta:
                app_label = 'model_fields'

        class Comment(models.Model):
            article = models.ForeignKey(Article, on_delete=models.CASCADE)

            class Meta:
                app_label = 'model_fields'

        # Create the tables
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(Article)
            schema_editor.create_model(Comment)

        try:
            # Create an article that won't be in the default manager
            hidden_article = Article._base_manager.create(title='Hidden Article')

            # Verify it's not in the default manager
            self.assertEqual(Article.objects.count(), 0)

            # But it's in the base manager
            self.assertEqual(Article._base_manager.count(), 1)

            # Create a comment instance
            comment = Comment(article=hidden_article)

            # Get the article field
            article_field = Comment._meta.get_field('article')

            # Validation should succeed with _base_manager
            try:
                article_field.validate(hidden_article.pk, comment)
            except ValidationError as e:
                self.fail(
                    f"ForeignKey validation failed: {e}. "
                    "Validation should use _base_manager to include all objects."
                )

        finally:
            # Clean up the tables
            with connection.schema_editor() as schema_editor:
                schema_editor.delete_model(Comment)
                schema_editor.delete_model(Article)
