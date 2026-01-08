#!/usr/bin/env python
"""
Test script to reproduce the CheckConstraint OR bug
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.settings')
sys.path.insert(0, os.path.dirname(__file__))

django.setup()

from django.db import models, connection
from django.db.models.constraints import CheckConstraint

# Create a test model
class TestConstraint(models.Model):
    field_1 = models.IntegerField(blank=True, null=True)
    flag = models.BooleanField(blank=False, null=False)

    class Meta:
        app_label = 'tests'
        constraints = [
            CheckConstraint(
                check=models.Q(flag__exact=True, field_1__isnull=False) |
                      models.Q(flag__exact=False),
                name='field_1_has_value_if_flag_set'
            ),
        ]

# Get the check constraint SQL
constraint = TestConstraint._meta.constraints[0]
from django.db.backends.base.schema import BaseSchemaMigration

# Create a schema editor
schema_editor = connection.schema_editor()

# Generate the SQL
check_sql = constraint._get_check_sql(TestConstraint, schema_editor)
print("Generated CHECK SQL:")
print(check_sql)
print()

# Expected SQL (without table name prefix in check constraint)
expected_patterns = [
    '"field_1" IS NOT NULL',  # Should not have table prefix
    '"flag" = 1',  # Should not have table prefix in OR clause
]

# Check for the bug (table name in check constraint)
bug_patterns = [
    '"new__tests_testconstraint"."field_1"',
    '"new__tests_testconstraint"."flag"',
]

print("Checking for the bug...")
bug_found = False
for pattern in bug_patterns:
    if pattern in check_sql:
        print(f"  BUG FOUND: {pattern}")
        bug_found = True
    else:
        print(f"  OK: {pattern} not in SQL")

print()
if bug_found:
    print("The bug is still present - CHECK constraint has table name prefix!")
else:
    print("Bug fix verified - CHECK constraint doesn't have table name prefix!")
