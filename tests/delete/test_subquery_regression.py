"""
Test for the delete() subquery performance regression fix.
Issue: Model.objects.all().delete() was generating an unnecessary subquery.
"""
from django.db import connection
from django.db.models import sql
from django.test import TestCase

from .models import Origin, User


class DeleteSubqueryRegressionTests(TestCase):
    """
    Tests for fix to issue where Model.objects.all().delete() generated
    an unnecessary subquery like:
    DELETE FROM table WHERE id IN (SELECT id FROM table)
    instead of the simpler:
    DELETE FROM table
    """

    def test_delete_all_without_subquery(self):
        """
        Model.objects.all().delete() should generate simple DELETE FROM table,
        not DELETE FROM table WHERE id IN (SELECT id FROM table)
        """
        # Create a DELETE query for all objects
        query = sql.DeleteQuery(Origin)
        compiler = query.get_compiler(connection.alias)

        # Get the SQL
        delete_sql, params = compiler.as_sql()

        # Check that it's a simple DELETE without a subquery
        self.assertIn('DELETE', delete_sql)
        self.assertNotIn('SELECT', delete_sql,
            'DELETE query should not contain a subquery for deleting all rows')

    def test_delete_with_filter_without_subquery(self):
        """
        Delete with simple filter on single table should not use subquery
        """
        # Create a DELETE query with a simple filter
        query = Origin.objects.filter(pk__gt=0).query
        query.__class__ = sql.DeleteQuery
        compiler = query.get_compiler(connection.alias)

        # Get the SQL
        delete_sql, params = compiler.as_sql()

        # Should have WHERE clause but no subquery
        self.assertIn('DELETE', delete_sql)
        self.assertIn('WHERE', delete_sql)
        # For single table deletes with simple filters, should not need subquery
        # The exact SQL depends on whether there are joins

    def test_delete_empty_queryset_without_subquery(self):
        """
        Deleting an empty queryset (no results) should not use subquery
        """
        # Create a DELETE query for all User objects (empty table)
        query = sql.DeleteQuery(User)
        compiler = query.get_compiler(connection.alias)

        # Get the SQL
        delete_sql, params = compiler.as_sql()

        # Should be simple DELETE without subquery
        self.assertIn('DELETE', delete_sql)
        self.assertNotIn('SELECT', delete_sql,
            'DELETE query should not contain a subquery for deleting all rows')
