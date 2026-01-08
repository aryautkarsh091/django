#!/usr/bin/env python
"""
Test script to reproduce the CheckConstraint OR bug
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.settings')
os.environ.setdefault('DJANGO_TESTS_SQLITE_IN_MEMORY', 'True')

# Add tests directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'tests'))

# Configure Django settings before importing models
from django.conf import settings
if not settings.configured:
    from tests.settings import *

import django
django.setup()

from django.db import models, connection
from django.db.models.constraints import CheckConstraint
from django.db.models.sql.query import Query

# Create a test model
class TestConstraint(models.Model):
    field_1 = models.IntegerField(blank=True, null=True)
    flag = models.BooleanField(blank=False, null=False)

    class Meta:
        app_label = 'constraints'

# Test the issue: Create a Q object with OR and AND
q_object = models.Q(flag__exact=True, field_1__isnull=False) | models.Q(flag__exact=False)

# Build the where clause using the same method as CheckConstraint
query = Query(model=TestConstraint)
where = query.build_where(q_object)

# Get the SQL
compiler = query.get_compiler(connection=connection)
sql, params = where.as_sql(compiler, connection)

print("Generated WHERE SQL:")
print(sql)
print()

# Check for the bug (table name in check constraint)
bug_patterns = [
    'testconstraint.',
]

print("Checking for the bug...")
bug_found = False
for pattern in bug_patterns:
    if pattern in sql.lower():
        print(f"  BUG FOUND: Table prefix '{pattern}' in SQL!")
        bug_found = True
        break

if not bug_found:
    print("  OK: No table prefix in SQL")

print()
if bug_found:
    print("The bug is present - WHERE clause has table name prefix in part of it!")
else:
    print("Bug fix verified - WHERE clause doesn't have table name prefix!")
