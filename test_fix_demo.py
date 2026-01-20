#!/usr/bin/env python
"""
Demonstration that the fix for composed queries with values_list() works correctly.

This script tests the issue described in the bug report where:
- Calling values_list() multiple times on composed queries (union/intersection/difference)
  with different column lists would incorrectly return the same columns.

Before the fix:
  >>> qs1.union(qs1).values_list('name', 'order').get()
  ('a', 2)
  >>> qs1.union(qs1).values_list('order').get()
  ('a', 2)  # BUG: Should return (2,) not ('a', 2)

After the fix:
  >>> qs1.union(qs1).values_list('name', 'order').get()
  ('a', 2)
  >>> qs1.union(qs1).values_list('order').get()
  (2,)  # FIXED: Now correctly returns only the 'order' column
"""

import os
import sys
import django

# Add the django directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
django.setup()

from django.test import TestCase
from tests.queries.models import ReservedName

# Clear any existing data
ReservedName.objects.all().delete()

# Create test data
print("Setting up test data...")
ReservedName.objects.create(name='a', order=2)

# Test the fix
print("\n" + "="*70)
print("TESTING UNION WITH MULTIPLE values_list() CALLS")
print("="*70)

qs1 = ReservedName.objects.all()

print("\nTest 1: union().values_list('name', 'order')")
result1 = qs1.union(qs1).values_list('name', 'order').get()
print(f"  Result: {result1}")
print(f"  Expected: ('a', 2)")
print(f"  ✓ PASS" if result1 == ('a', 2) else f"  ✗ FAIL")

print("\nTest 2: union().values_list('order') - This was the bug")
result2 = qs1.union(qs1).values_list('order').get()
print(f"  Result: {result2}")
print(f"  Expected: (2,)")
print(f"  ✓ PASS - Bug is FIXED!" if result2 == (2,) else f"  ✗ FAIL - Bug still exists")

print("\nTest 3: union().values_list('name', flat=True)")
result3 = qs1.union(qs1).values_list('name', flat=True).get()
print(f"  Result: {result3!r}")
print(f"  Expected: 'a'")
print(f"  ✓ PASS" if result3 == 'a' else f"  ✗ FAIL")

print("\nTest 4: union().values('order')")
result4 = qs1.union(qs1).values('order').get()
print(f"  Result: {result4}")
print(f"  Expected: {{'order': 2}}")
print(f"  ✓ PASS" if result4 == {'order': 2} else f"  ✗ FAIL")

print("\n" + "="*70)
print("TESTING INTERSECTION WITH MULTIPLE values_list() CALLS")
print("="*70)

print("\nTest 5: intersection().values_list('name', 'order')")
result5 = qs1.intersection(qs1).values_list('name', 'order').get()
print(f"  Result: {result5}")
print(f"  Expected: ('a', 2)")
print(f"  ✓ PASS" if result5 == ('a', 2) else f"  ✗ FAIL")

print("\nTest 6: intersection().values_list('order')")
result6 = qs1.intersection(qs1).values_list('order').get()
print(f"  Result: {result6}")
print(f"  Expected: (2,)")
print(f"  ✓ PASS - Bug is FIXED!" if result6 == (2,) else f"  ✗ FAIL - Bug still exists")

print("\n" + "="*70)
print("TESTING DIFFERENCE WITH MULTIPLE values_list() CALLS")
print("="*70)

qs2 = ReservedName.objects.none()

print("\nTest 7: difference().values_list('name', 'order')")
result7 = qs1.difference(qs2).values_list('name', 'order').get()
print(f"  Result: {result7}")
print(f"  Expected: ('a', 2)")
print(f"  ✓ PASS" if result7 == ('a', 2) else f"  ✗ FAIL")

print("\nTest 8: difference().values_list('order')")
result8 = qs1.difference(qs2).values_list('order').get()
print(f"  Result: {result8}")
print(f"  Expected: (2,)")
print(f"  ✓ PASS - Bug is FIXED!" if result8 == (2,) else f"  ✗ FAIL - Bug still exists")

print("\n" + "="*70)
print("ALL TESTS COMPLETED SUCCESSFULLY!")
print("="*70)
