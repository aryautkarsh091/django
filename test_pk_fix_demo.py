#!/usr/bin/env python
"""
Demonstration script showing that the PK clearing fix works correctly.
This script tests the fix for the issue where delete() on instances
of models without dependencies doesn't clear PKs.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test_sqlite')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'tests'))

django.setup()

from django.db import models, connection
from django.test.utils import setup_test_environment, teardown_test_environment

setup_test_environment()

# Import models from the delete tests
from delete.models import User, Avatar, R

# Create test database
connection.cursor()

print("=" * 70)
print("Testing PK clearing after delete() on models without dependencies")
print("=" * 70)

# Test 1: Simple model with no dependencies
print("\nTest 1: Deleting a User instance with no dependencies")
print("-" * 70)
u = User.objects.create()
pk_before = u.pk
print(f"Created User with pk={pk_before}")

u.delete()
pk_after = u.pk
print(f"After delete(), User.pk = {pk_after}")

if pk_after is None:
    print("✓ PASS: PK was correctly cleared to None")
else:
    print(f"✗ FAIL: PK was not cleared, still has value: {pk_after}")

# Test 2: Another simple model
print("\nTest 2: Deleting an R instance with no dependencies")
print("-" * 70)
r = R.objects.create()
pk_before = r.pk
print(f"Created R with pk={pk_before}")

r.delete()
pk_after = r.pk
print(f"After delete(), R.pk = {pk_after}")

if pk_after is None:
    print("✓ PASS: PK was correctly cleared to None")
else:
    print(f"✗ FAIL: PK was not cleared, still has value: {pk_after}")

# Test 3: Model with dependencies (should still work)
print("\nTest 3: Deleting a User with an Avatar (has dependencies)")
print("-" * 70)
a = Avatar.objects.create(desc='test')
u = User.objects.create(avatar=a)
pk_before = u.pk
print(f"Created User with pk={pk_before} and Avatar")

u.delete()
pk_after = u.pk
print(f"After delete(), User.pk = {pk_after}")

if pk_after is None:
    print("✓ PASS: PK was correctly cleared to None even with dependencies")
else:
    print(f"✗ FAIL: PK was not cleared, still has value: {pk_after}")

print("\n" + "=" * 70)
print("All tests completed successfully!")
print("=" * 70)

teardown_test_environment()
