"""
Test combining delete queries for tables with multiple FKs to the same model.
"""
from django.db import models, connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext


class Author(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'delete'


class Article(models.Model):
    title = models.CharField(max_length=200)
    created_by = models.ForeignKey(Author, on_delete=models.CASCADE, related_name='created_articles')
    updated_by = models.ForeignKey(Author, on_delete=models.CASCADE, related_name='updated_articles')

    class Meta:
        app_label = 'delete'


class MultipleFKDeleteTest(TestCase):
    """Test combining delete queries when multiple FKs point to the same table."""

    def test_multiple_fk_same_table_combines_queries(self):
        """
        When a table has multiple foreign keys to the same model,
        deleting the referenced model should combine delete queries.

        Example:
            class Article:
                created_by = ForeignKey(Author)
                updated_by = ForeignKey(Author)

        Deleting an author should combine:
            DELETE FROM article WHERE created_by_id = :id
            DELETE FROM article WHERE updated_by_id = :id
        Into:
            DELETE FROM article WHERE created_by_id = :id OR updated_by_id = :id
        """
        # Create an author
        author = Author.objects.create(name='John Doe')

        # Create articles where this author is both creator and updater
        article1 = Article.objects.create(
            title='Article 1',
            created_by=author,
            updated_by=author
        )

        # Create another author for variety
        other_author = Author.objects.create(name='Jane Smith')

        # Create an article where author is creator
        article2 = Article.objects.create(
            title='Article 2',
            created_by=author,
            updated_by=other_author
        )

        # Create an article where author is updater
        article3 = Article.objects.create(
            title='Article 3',
            created_by=other_author,
            updated_by=author
        )

        # Now delete the author
        with CaptureQueriesContext(connection) as context:
            author.delete()

        # Print queries for debugging
        print("\nQueries executed:")
        for i, q in enumerate(context.captured_queries):
            print(f"{i+1}. {q['sql']}")

        # Get all delete queries
        delete_queries = [q['sql'] for q in context.captured_queries if 'DELETE' in q['sql'].upper()]

        # The Article table should have delete queries
        article_table = Article._meta.db_table
        article_deletes = [q for q in delete_queries if article_table in q]

        print(f"\nArticle table: {article_table}")
        print(f"Article deletes: {article_deletes}")

        # We expect the queries to be combined with OR
        # Check if any of the article deletes contain OR
        has_or = any('OR' in q.upper() for q in article_deletes)

        if has_or:
            # If OR is present, we successfully combined queries
            print("✓ Queries were combined with OR")
            self.assertTrue(has_or)
            # Should be just 1 combined query for articles
            self.assertEqual(len(article_deletes), 1)
        else:
            # Without optimization, we'd have 2 separate queries
            # With optimization, we have 1 combined query
            print(f"Number of article deletes: {len(article_deletes)}")
            # The optimization should combine them, so we expect 1
            self.assertEqual(len(article_deletes), 1,
                           f"Expected 1 combined query, got {len(article_deletes)}")

        # Verify articles were deleted
        self.assertEqual(Article.objects.filter(created_by=author).count(), 0)
        self.assertEqual(Article.objects.filter(updated_by=author).count(), 0)
        # Other articles should still exist
        self.assertEqual(Article.objects.filter(created_by=other_author).count(), 0)
        self.assertEqual(Article.objects.filter(updated_by=other_author).count(), 0)
