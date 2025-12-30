"""
Test case for the bug fix: ordering with expressions in Meta.ordering
during multi-table inheritance.

This test specifically checks that OrderBy expressions in Meta.ordering
don't cause crashes when used with multi-table inheritance and when
ordering is inherited through foreign key relationships.
"""
from django.db import models
from django.db.models import F
from django.db.models.expressions import OrderBy
from django.test import TestCase, skipUnlessDBFeature

from .models import Article, Author, Reference


class OrderByExpressionsTest(TestCase):
    """
    Test that OrderBy expressions in Meta.ordering work correctly,
    especially with multi-table inheritance scenarios.
    """

    @classmethod
    def setUpTestData(cls):
        cls.author1 = Author.objects.create(name='Author A')
        cls.author2 = Author.objects.create(name='Author B')

        cls.article1 = Article.objects.create(
            author=cls.author1,
            second_author=cls.author2,
            headline='Article 1',
            pub_date='2022-01-01'
        )
        cls.article2 = Article.objects.create(
            author=cls.author2,
            second_author=cls.author1,
            headline='Article 2',
            pub_date='2022-01-02'
        )

    def test_article_ordering_with_expressions(self):
        """
        Test that Article model with OrderBy expressions in Meta.ordering
        can be queried successfully.

        Article has the following ordering:
        ordering = (
            '-pub_date',
            'headline',
            models.F('author__name').asc(),
            OrderBy(models.F('second_author__name')),
        )
        """
        # This should not crash
        articles = list(Article.objects.all())
        self.assertEqual(len(articles), 2)
        # Verify the ordering is applied correctly (most recent first)
        self.assertEqual(articles[0].headline, 'Article 2')
        self.assertEqual(articles[1].headline, 'Article 1')

    def test_reference_ordering_with_parent_expressions(self):
        """
        Test that Reference model can use parent's ordering which contains
        OrderBy expressions.

        This is the key test for the bug fix. Reference has:
        ordering = ('article',)

        And it references OrderedByAuthorArticle which is a proxy of Article,
        which has OrderBy expressions in its Meta.ordering. This triggers
        the find_ordering_name recursion that was causing the crash.
        """
        # Create references
        ref1 = Reference.objects.create(article_id=self.article1.pk)
        ref2 = Reference.objects.create(article_id=self.article2.pk)

        # This should not crash - it used to fail with:
        # TypeError: 'OrderBy' object is not subscriptable
        references = list(Reference.objects.all())
        self.assertEqual(len(references), 2)

        # The references should be ordered by article, which uses the parent's
        # complex ordering including expressions
        self.assertEqual(references[0].id, ref2.id)
        self.assertEqual(references[1].id, ref1.id)

    def test_orderby_expression_in_queryset(self):
        """
        Test that OrderBy expressions can be used directly in querysets.
        """
        # This should work regardless of the bug fix, but it's good to verify
        articles = list(Article.objects.order_by(F('headline').desc()))
        self.assertEqual(len(articles), 2)
        self.assertEqual(articles[0].headline, 'Article 2')
        self.assertEqual(articles[1].headline, 'Article 1')
