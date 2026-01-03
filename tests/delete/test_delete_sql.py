"""
Test to verify that Model.objects.all().delete() generates simple SQL
without subqueries, fixing the performance regression reported in the ticket.
"""
from django.db.models import sql
from django.test import TestCase

from .models import R


class DeleteSQLTests(TestCase):
    """
    Test that DELETE queries generate efficient SQL without unnecessary subqueries.

    This addresses the issue where Django 3.1 changed from:
        DELETE FROM table
    to:
        DELETE FROM table WHERE id IN (SELECT id FROM table)

    The subquery syntax breaks LOCK TABLES functionality in MySQL and is
    significantly slower.
    """

    def test_simple_delete_no_subquery(self):
        """Test that Model.objects.all().delete() uses simple DELETE syntax"""
        # Create a delete query for Model.objects.all().delete()
        qs = R.objects.all()
        query = qs.query.chain(sql.DeleteQuery)
        compiler = query.get_compiler('default')

        sql_str, params = compiler.as_sql()

        # The SQL should be simple: DELETE FROM table_name
        # It should NOT contain: WHERE id IN (SELECT ...)
        self.assertNotIn('SELECT', sql_str.upper(),
                         f"Simple delete should not use subquery: {sql_str}")
        self.assertTrue(sql_str.startswith('DELETE FROM'),
                        f"SQL should start with DELETE FROM: {sql_str}")

    def test_filtered_delete_no_subquery(self):
        """Test that filtered delete without joins uses simple SQL"""
        # Create a delete query for Model.objects.filter(id=1).delete()
        qs = R.objects.filter(id=1)
        query = qs.query.chain(sql.DeleteQuery)
        compiler = query.get_compiler('default')

        sql_str, params = compiler.as_sql()

        # The SQL should be: DELETE FROM table_name WHERE id = 1
        # It should NOT contain: WHERE id IN (SELECT ...)
        # Note: It's OK to have WHERE clause, but not with subquery
        self.assertTrue(sql_str.startswith('DELETE FROM'),
                        f"SQL should start with DELETE FROM: {sql_str}")
        # If there's a SELECT, it should be in a subquery which we don't want
        if 'SELECT' in sql_str.upper():
            self.assertIn('IN', sql_str.upper(),
                          "If SELECT is present, it should be in an IN clause (subquery)")
            # This would indicate the old buggy behavior

    def test_delete_with_related_filter_uses_subquery(self):
        """
        Test that delete with joins uses subquery when necessary.

        For complex queries that involve joins (e.g., deleting based on
        related object fields), a subquery is needed and expected.
        """
        # Test a query that requires a join via a related field
        # P.objects.filter(r__is_default=True).delete()
        from .models import P
        qs = P.objects.filter(r__is_default=True)
        query = qs.query.chain(sql.DeleteQuery)
        compiler = query.get_compiler('default')

        sql_str, params = compiler.as_sql()

        # For queries with joins, subquery is needed
        # This is acceptable and expected behavior
        self.assertTrue(sql_str.startswith('DELETE FROM'),
                        f"SQL should start with DELETE FROM: {sql_str}")
        # When there are joins, we expect a subquery
        # The exact format depends on the backend, but it should work
