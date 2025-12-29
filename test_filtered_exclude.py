#!/usr/bin/env python
import os
import sys
import django

# Setup Django
sys.path.insert(0, 'tests')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test_sqlite')

django.setup()

from django.db import connection
from django.test.utils import setup_test_environment, teardown_test_environment
from django.db import connections
from django.test import TestCase

# Create test database
from django.core.management import call_command
from django.db.backends.base.creation import BaseDatabaseCreation

# Use the test framework
from filtered_relation.tests import FilteredRelationTests

# Create instance and setup test data
test = FilteredRelationTests()
test._testMethodName = 'test_with_exclude'
test._testMethodDoc = None
test._cleanups = []
test._subtest = None

# Setup class
FilteredRelationTests.setUpClass()
FilteredRelationTests.setUpTestData()

# Try the queries
from filtered_relation.models import Author
from django.db.models import FilteredRelation, Q

print("All authors:", list(Author.objects.all().values('id', 'name')))

# Test without filter/exclude
qs1 = Author.objects.annotate(
    book_alice=FilteredRelation('book', condition=Q(book__title__iexact='poem by alice')),
)
print("\nJust annotate:", list(qs1.values('id', 'name')))
print("SQL:", qs1.query)

# Test with filter
qs2 = Author.objects.annotate(
    book_alice=FilteredRelation('book', condition=Q(book__title__iexact='poem by alice')),
).filter(book_alice__isnull=False)
print("\nWith filter(book_alice__isnull=False):", list(qs2.values('id', 'name')))
print("SQL:", qs2.query)

# Test with exclude
qs3 = Author.objects.annotate(
    book_alice=FilteredRelation('book', condition=Q(book__title__iexact='poem by alice')),
).exclude(book_alice__isnull=False)
print("\nWith exclude(book_alice__isnull=False):", list(qs3.values('id', 'name')))
print("SQL:", qs3.query)

# Cleanup
FilteredRelationTests.tearDownClass()
