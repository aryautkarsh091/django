#!/usr/bin/env python
"""
Script to demonstrate the combined fast delete optimization.

This script shows how the optimization reduces the number of database queries
when deleting objects with multiple foreign key relationships to the same table.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'tests'))

django.setup()

from django.test.utils import setup_test_environment, teardown_test_environment
from django.db import connection
from django.test import TestCase

# Import test models
from tests.delete.models import Person, Note, Entry

setup_test_environment()

# Create test database
from django.core.management import call_command
from django.db import connections
from django.test.utils import get_unique_databases_and_mirrors

for alias in connections:
    connection = connections[alias]
    connection.ensure_connection()
    if connection.settings_dict['TEST']['MIRROR']:
        continue
    connection.creation.create_test_db(verbosity=1, autoclobber=True, serialize=False)

print("\n" + "="*70)
print("Demonstrating Combined Fast Delete Optimization")
print("="*70)

# Test 1: Person with ManyToMany self-reference
print("\n1. Testing Person.friends (ManyToMany self-reference)")
print("-" * 70)
person1 = Person.objects.create()
person2 = Person.objects.create()
person1.friends.add(person2)

print(f"Created 2 Person objects with friendship relation")
print(f"Person {person1.pk} is friends with Person {person2.pk}")

# Enable query logging
from django.conf import settings
settings.DEBUG = True

# Delete and count queries
from django.db import reset_queries
reset_queries()

person1.delete()

queries = connection.queries
print(f"\nQueries executed: {len(queries)}")
for i, query in enumerate(queries, 1):
    sql = query['sql']
    # Truncate long IN clauses for readability
    if 'IN (' in sql and len(sql) > 200:
        sql = sql[:200] + '...'
    print(f"{i}. {sql}")

print(f"\n✓ Expected: 2 queries (1 for through table with OR, 1 for person)")
print(f"✓ Without optimization: 3 queries (2 separate for through table, 1 for person)")

# Test 2: Entry with multiple FKs to Note
print("\n\n2. Testing Entry with created_by and updated_by (multiple FKs)")
print("-" * 70)
note = Note.objects.create()
Entry.objects.create(created_by=note, updated_by=note)
Entry.objects.create(created_by=note, updated_by=note)

print(f"Created 1 Note and 2 Entry objects referencing it")

# Delete and count queries
reset_queries()
note.delete()

queries = connection.queries
print(f"\nQueries executed: {len(queries)}")
for i, query in enumerate(queries, 1):
    sql = query['sql']
    # Truncate long IN clauses for readability
    if 'IN (' in sql and len(sql) > 200:
        sql = sql[:200] + '...'
    print(f"{i}. {sql}")

print(f"\n✓ Expected: 2 queries (1 for entries with OR, 1 for note)")
print(f"✓ Without optimization: 3 queries (2 separate for entries, 1 for note)")

print("\n" + "="*70)
print("Summary: The optimization combines DELETE queries for the same table")
print("using OR conditions, reducing database roundtrips.")
print("="*70 + "\n")

# Cleanup
teardown_test_environment()
for alias in connections:
    connection = connections[alias]
    if connection.settings_dict['TEST']['MIRROR']:
        continue
    connection.creation.destroy_test_db(verbosity=0)
