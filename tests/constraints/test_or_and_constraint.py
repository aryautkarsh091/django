"""
Test for the OR/AND CheckConstraint bug

This test module covers the issue where CheckConstraint with OR operator
generates incorrect SQL on SQLite and Oracle when mixing OR and AND clauses.

The bug manifested as mixing Col (with table prefix) and SimpleCol (without table prefix)
in the same check constraint, causing migration failures with "malformed database schema"
errors when SQLite tried to rename tables.
"""
from django.db import models, connection
from django.db.models.sql.query import Query
from django.test import SimpleTestCase


class CheckConstraintORAndBugTest(SimpleTestCase):
    """Test that OR and AND in check constraints don't mix Col and SimpleCol"""

    def _check_sql_has_no_table_prefix(self, sql, model):
        """Helper to check if SQL has no table prefix in column references."""
        table_name = model._meta.db_table

        # Check for variations of table prefix
        patterns_to_check = [
            f'"{table_name}".',
            f"'{table_name}'.",
            f'{table_name}.',
        ]

        for pattern in patterns_to_check:
            if pattern in sql:
                return False, pattern
        return True, None

    def test_check_constraint_with_or_and_and(self):
        """
        Test that when a check constraint has both OR and AND clauses,
        all column references use SimpleCol (without table prefix).

        This reproduces the bug described in:
        CheckConstraint with OR operator generates incorrect SQL on SQLite and Oracle
        """
        # Create a test model
        class TestConstraintORAnd(models.Model):
            field_1 = models.IntegerField(blank=True, null=True)
            flag = models.BooleanField(blank=False, null=False)

            class Meta:
                app_label = 'constraints'

        # Test the issue: Create a Q object with OR and AND
        # This creates: (field_1 IS NOT NULL AND flag = True) OR (flag = False)
        q_object = models.Q(flag__exact=True, field_1__isnull=False) | models.Q(flag__exact=False)

        # Build the where clause using the same method as CheckConstraint
        query = Query(model=TestConstraintORAnd)
        where = query.build_where(q_object)

        # Get the SQL
        compiler = query.get_compiler(connection=connection)
        sql, params = where.as_sql(compiler, connection)

        # The bug is when table prefix appears in the SQL:
        # BAD: ((table_name.field_1 IS NOT NULL AND table_name.flag = 1) OR flag = 0)
        # GOOD: (("field_1" IS NOT NULL AND "flag" = 1) OR "flag" = 0)

        ok, pattern = self._check_sql_has_no_table_prefix(sql, TestConstraintORAnd)
        self.assertTrue(
            ok,
            f"CheckConstraint has table name prefix '{pattern}' in SQL: {sql}"
        )

    def test_check_constraint_with_nested_or(self):
        """
        Test deeply nested OR/AND combinations to ensure simple_col
        parameter is properly passed through recursive _add_q calls.
        """
        class TestConstraintNested(models.Model):
            a = models.IntegerField()
            b = models.IntegerField()
            c = models.IntegerField()

            class Meta:
                app_label = 'constraints'

        # Create a more complex Q object with nested OR/AND
        # (a > 0 AND b > 0) OR (c > 0 AND a < 10) OR (b < 5)
        q_object = (
            models.Q(a__gt=0, b__gt=0) |
            models.Q(c__gt=0, a__lt=10) |
            models.Q(b__lt=5)
        )

        query = Query(model=TestConstraintNested)
        where = query.build_where(q_object)

        compiler = query.get_compiler(connection=connection)
        sql, params = where.as_sql(compiler, connection)

        ok, pattern = self._check_sql_has_no_table_prefix(sql, TestConstraintNested)
        self.assertTrue(
            ok,
            f"Nested CheckConstraint has table name prefix '{pattern}' in SQL: {sql}"
        )

    def test_check_constraint_with_and_or_and(self):
        """
        Test AND OR AND pattern to ensure proper handling of mixed connectors.
        """
        class TestConstraintMixed(models.Model):
            x = models.IntegerField()
            y = models.IntegerField()
            z = models.IntegerField()

            class Meta:
                app_label = 'constraints'

        # Create Q object with AND OR AND pattern
        # (x > 0 AND y > 0) OR (z > 0 AND x < 10)
        q_object = (
            models.Q(x__gt=0, y__gt=0) |
            models.Q(z__gt=0, x__lt=10)
        )

        query = Query(model=TestConstraintMixed)
        where = query.build_where(q_object)

        compiler = query.get_compiler(connection=connection)
        sql, params = where.as_sql(compiler, connection)

        ok, pattern = self._check_sql_has_no_table_prefix(sql, TestConstraintMixed)
        self.assertTrue(
            ok,
            f"Mixed AND/OR CheckConstraint has table name prefix '{pattern}' in SQL: {sql}"
        )
