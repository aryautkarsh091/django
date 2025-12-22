#!/usr/bin/env python
"""
Manual test to verify the fix for the union queryset ordering bug.
This script reproduces the exact scenario from the bug report.
"""
import sys
import os

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

import django
django.setup()

from tests.queries.models import Number

# Clean up and create test data
print("Setting up test data...")
Number.objects.all().delete()
for num in [10, 11, 16, 17]:
    Number.objects.create(num=num)

print("\n1. Creating union queryset with ordering...")
qs = (
    Number.objects.filter(num__in=[10, 11])
    .union(Number.objects.filter(num__in=[16, 17]))
    .order_by('num')
)

print("2. Evaluating the union queryset:")
result1 = list(qs)
print(f"   Result: {[n.num for n in result1]}")

print("\n3. Creating derived queryset with order_by().values_list('num', flat=True)...")
derived_qs = qs.order_by().values_list('num', flat=True)

print("4. Evaluating the derived queryset:")
derived_result = list(derived_qs)
print(f"   Result: {derived_result}")

print("\n5. Re-evaluating the original union queryset (this used to fail)...")
try:
    result2 = list(qs)
    print(f"   Result: {[n.num for n in result2]}")
    print("\n✓ SUCCESS: Bug is fixed! The original queryset can be re-evaluated.")
except Exception as e:
    print(f"\n✗ FAILURE: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n6. Verifying the original queryset still returns model instances:")
if all(isinstance(obj, Number) for obj in result2):
    print("   ✓ All objects are Number instances")
else:
    print("   ✗ Some objects are not Number instances")
    sys.exit(1)

print("\n✅ All tests passed!")
