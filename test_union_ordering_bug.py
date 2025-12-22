#!/usr/bin/env python
"""
Test script to reproduce the union queryset ordering bug.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

from tests.queries.models import Number

# Create test data
Number.objects.all().delete()
for i in [10, 11, 16, 17]:
    Number.objects.create(num=i)

print("Testing union queryset with ordering...")

# Create union with ordering
qs = (
    Number.objects.filter(pk__in=[10, 11])
    .union(Number.objects.filter(pk__in=[16, 17]))
    .order_by('num')
)

print(f"Union queryset with ordering: {list(qs)}")

# This causes re-evaluation of the original qs to break
derived_qs = qs.order_by().values_list('pk', flat=True)
print(f"Derived queryset (no ordering, values_list): {list(derived_qs)}")

# Try to evaluate the original qs again - this should work but will break
try:
    print(f"Original queryset re-evaluated: {list(qs)}")
    print("✓ SUCCESS: Bug is fixed!")
except Exception as e:
    print(f"✗ FAILURE: Bug reproduced - {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
