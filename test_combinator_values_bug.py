"""
Test script to reproduce the bug where composed queries cannot change
the list of columns with values()/values_list() when called multiple times.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

# Configure Django settings
from django.conf import settings
if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
            'tests.queries',
        ],
        SECRET_KEY='test-secret-key',
    )

django.setup()

from django.db import connection
from django.core.management import call_command
from tests.queries.models import ReservedName

# Create tables
with connection.schema_editor() as schema_editor:
    schema_editor.create_model(ReservedName)

# Test the bug
print("Creating test data...")
ReservedName.objects.create(name='a', order=2)

print("\nTest 1: union().values_list('name', 'order')")
qs1 = ReservedName.objects.all()
result1 = qs1.union(qs1).values_list('name', 'order').get()
print(f"Result: {result1}")
print(f"Expected: ('a', 2)")
print(f"PASS: {result1 == ('a', 2)}")

print("\nTest 2: union().values_list('order') - THIS IS THE BUG")
result2 = qs1.union(qs1).values_list('order').get()
print(f"Result: {result2}")
print(f"Expected: (2,)")
print(f"BUG: {result2 != (2,)} - Got {result2} instead of (2,)")

print("\nTest 3: Verifying the issue - values_list is not updating")
print("This shows that the second values_list() call doesn't change the columns")
combined = qs1.union(qs1)
print(f"combined.values_list('name', 'order').get() = {combined.values_list('name', 'order').get()}")
print(f"combined.values_list('order').get() = {combined.values_list('order').get()}")
print(f"Issue: Second call should return (2,) but returns ('a', 2)")
