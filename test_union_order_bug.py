"""Test to reproduce the union ordering bug"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
django.setup()

from tests.queries.models import Number
from django.db import connection
from django.test.utils import setup_test_environment, teardown_test_environment

# Setup test environment
setup_test_environment()
connection.cursor().execute("DELETE FROM queries_number")
connection.cursor().execute("DELETE FROM sqlite_sequence WHERE name='queries_number'")

# Create test data
for i in range(1, 20):
    Number.objects.create(num=i, id=i)

print("Created numbers:", list(Number.objects.values_list('id', flat=True)))

# Reproduce the bug
print("\n=== Testing union with ordering ===")
qs = (
    Number.objects.filter(pk__in=[10, 11])
    .union(Number.objects.filter(pk__in=[16, 17]))
    .order_by('num')
)

print("Union queryset with order_by('num'):")
print("  Result:", list(qs.values_list('pk', flat=True)))

# This causes re-evaluation of the original qs to break
print("\nDerived queryset with order_by().values_list('pk', flat=True):")
derived = qs.order_by().values_list('pk', flat=True)
print("  Result:", list(derived))

# Now try to evaluate the original again - this should break
print("\nOriginal queryset again:")
try:
    result = list(qs.values_list('pk', flat=True))
    print("  Result:", result)
except Exception as e:
    print(f"  ERROR: {e}")

teardown_test_environment()
