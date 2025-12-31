"""
Tests for proper whitespace in CREATE INDEX statements.

This tests the fix for https://code.djangoproject.com/ticket/XXXXX
which ensures proper whitespace in CREATE INDEX statements:
- Between column name and DESC/ASC ordering
- Between opclass and column ordering (DESC/ASC)
- No trailing whitespace when only opclass is specified
"""
from unittest import skipUnless

from django.db import connection
from django.db.models import Index
from django.test import TransactionTestCase

from .models import IndexedArticle2


class IndexWhitespaceTests(TransactionTestCase):
    """Test proper whitespace in CREATE INDEX SQL statements."""
    available_apps = ['indexes']

    def test_index_descending_order_whitespace(self):
        """
        Test that descending order has proper space between column name and DESC.

        Before fix: CREATE INDEX ... ("name"DESC)
        After fix:  CREATE INDEX ... ("name" DESC)
        """
        index = Index(fields=['-headline'], name='test_desc_idx')
        with connection.schema_editor() as editor:
            sql = str(index.create_sql(IndexedArticle2, editor))
            # Check that there's a space before DESC
            self.assertIn(editor.quote_name('headline') + ' DESC', sql)
            # Check that DESC is not directly concatenated
            self.assertNotIn(editor.quote_name('headline') + 'DESC', sql)

    def test_index_ascending_order_no_suffix(self):
        """
        Test that ascending order (no suffix) doesn't add extra whitespace.

        Ascending order should not append anything after the column name.
        """
        index = Index(fields=['headline'], name='test_asc_idx')
        with connection.schema_editor() as editor:
            sql = str(index.create_sql(IndexedArticle2, editor))
            # The column should appear with no trailing suffix for ascending
            # Just verify the index can be created without issues
            self.assertIn(editor.quote_name('headline'), sql)

    @skipUnless(connection.vendor == 'postgresql', 'PostgreSQL specific test')
    def test_index_opclass_ascending_no_trailing_space(self):
        """
        Test that opclass with ascending order has no trailing space.

        Before fix: CREATE INDEX ... ("name" text_pattern_ops )
        After fix:  CREATE INDEX ... ("name" text_pattern_ops)
        """
        index = Index(
            fields=['headline'],
            name='test_opclass_asc',
            opclasses=['varchar_pattern_ops']
        )
        with connection.schema_editor() as editor:
            sql = str(index.create_sql(IndexedArticle2, editor))
            # Check that there's no trailing space after opclass
            # The SQL should have the opclass followed by ) or comma, not space
            self.assertNotRegex(sql, r'varchar_pattern_ops\s+\)')
            self.assertNotRegex(sql, r'varchar_pattern_ops\s+,')
            # But the opclass should be there with proper spacing from column
            self.assertIn('varchar_pattern_ops', sql)

    @skipUnless(connection.vendor == 'postgresql', 'PostgreSQL specific test')
    def test_index_opclass_descending_proper_spacing(self):
        """
        Test that opclass with descending order has proper spacing.

        Should be: CREATE INDEX ... ("name" text_pattern_ops DESC)
        """
        index = Index(
            fields=['-body'],
            name='test_opclass_desc',
            opclasses=['text_pattern_ops']
        )
        with connection.schema_editor() as editor:
            sql = str(index.create_sql(IndexedArticle2, editor))
            # Check proper spacing: column opclass DESC
            # There should be space between opclass and DESC
            self.assertIn('text_pattern_ops DESC', sql)
            # Verify no double spaces
            self.assertNotIn('  ', sql)

    @skipUnless(connection.vendor == 'postgresql', 'PostgreSQL specific test')
    def test_index_multiple_columns_mixed_opclasses_ordering(self):
        """
        Test multiple columns with different opclasses and ordering.

        Should be: CREATE INDEX ... ("col1" opclass1 DESC, "col2" opclass2)
        """
        index = Index(
            fields=['-headline', 'body'],
            name='test_mixed',
            opclasses=['varchar_pattern_ops', 'text_pattern_ops']
        )
        with connection.schema_editor() as editor:
            sql = str(index.create_sql(IndexedArticle2, editor))
            # Check proper spacing for descending column with opclass
            self.assertIn('varchar_pattern_ops DESC', sql)
            # Check no trailing space for ascending column with opclass
            # The pattern should be: opclass followed by ) or comma
            self.assertNotRegex(sql, r'text_pattern_ops\s+\)')
            # Verify both columns are present
            self.assertIn(editor.quote_name('headline'), sql)
            self.assertIn(editor.quote_name('body'), sql)

    def test_index_multiple_columns_mixed_ordering(self):
        """
        Test multiple columns with different ordering without opclasses.

        Should be: CREATE INDEX ... ("col1" DESC, "col2")
        """
        index = Index(
            fields=['-headline', 'body'],
            name='test_mixed_order'
        )
        with connection.schema_editor() as editor:
            sql = str(index.create_sql(IndexedArticle2, editor))
            # Check proper spacing for DESC
            self.assertIn(editor.quote_name('headline') + ' DESC', sql)
            # Verify both columns are present
            self.assertIn(editor.quote_name('headline'), sql)
            self.assertIn(editor.quote_name('body'), sql)
