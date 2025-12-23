"""
Test script to reproduce the self-referencing foreign key ordering bug
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
sys.path.insert(0, os.path.dirname(__file__))

django.setup()

from django.db import models
from django.test import TestCase

# Define test models similar to the bug report
class OneModel(models.Model):
    class Meta:
        ordering = ("-id",)
        app_label = 'test_app'

    id = models.BigAutoField(primary_key=True)
    root = models.ForeignKey("OneModel", on_delete=models.CASCADE, null=True)
    oneval = models.BigIntegerField(null=True)

class TwoModel(models.Model):
    class Meta:
        app_label = 'test_app'

    id = models.BigAutoField(primary_key=True)
    record = models.ForeignKey(OneModel, on_delete=models.CASCADE)
    twoval = models.BigIntegerField(null=True)

# Test the queries
print("=" * 80)
print("Testing self-referencing FK ordering bug")
print("=" * 80)

# Test 1: order_by("record__root_id") - BUGGY
print("\n1. Testing order_by('record__root_id') - Expected: ASC with single JOIN")
qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
qs = qs.order_by("record__root_id")
query_str = str(qs.query)
print(f"Query: {query_str}")

# Check for issues
has_desc = "DESC" in query_str
has_multiple_joins = query_str.count("JOIN") > 1
print(f"  - Has DESC ordering: {has_desc} (should be False)")
print(f"  - Has multiple JOINs: {has_multiple_joins} (should be False)")
if has_desc or has_multiple_joins:
    print("  ❌ BUG CONFIRMED!")
else:
    print("  ✓ Working correctly")

# Test 2: order_by("record__root__id") - WORKING
print("\n2. Testing order_by('record__root__id') - Expected: ASC with single JOIN")
qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
qs = qs.order_by("record__root__id")
query_str = str(qs.query)
print(f"Query: {query_str}")
has_desc = "DESC" in query_str
has_multiple_joins = query_str.count("JOIN") > 1
print(f"  - Has DESC ordering: {has_desc} (should be False)")
print(f"  - Has multiple JOINs: {has_multiple_joins} (should be False)")
if has_desc or has_multiple_joins:
    print("  ❌ Issue found")
else:
    print("  ✓ Working correctly")

# Test 3: order_by("-record__root_id") - Should be DESC
print("\n3. Testing order_by('-record__root_id') - Expected: DESC with single JOIN")
qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
qs = qs.order_by("-record__root_id")
query_str = str(qs.query)
print(f"Query: {query_str}")
has_desc = "DESC" in query_str
has_asc = "ASC" in query_str
has_multiple_joins = query_str.count("JOIN") > 1
print(f"  - Has DESC ordering: {has_desc} (should be True)")
print(f"  - Has ASC ordering: {has_asc} (should be False)")
print(f"  - Has multiple JOINs: {has_multiple_joins} (should be False)")

# Test with the existing Tag model from tests/queries
from tests.queries.models import Tag, Note

print("\n" + "=" * 80)
print("Testing with existing Tag/Note models from tests/queries")
print("=" * 80)

# Test 4: order_by("tag__parent_id") with Tag having self-ref and ordering
print("\n4. Testing order_by('tag__parent_id') on Note model")
qs = Note.objects.filter(tag__name__in=['tag1', 'tag2'])
qs = qs.order_by("tag__parent_id")
query_str = str(qs.query)
print(f"Query: {query_str}")
has_desc = "DESC" in query_str
has_multiple_joins = query_str.count("JOIN") > 1
print(f"  - Has DESC ordering: {has_desc} (should be False)")
print(f"  - Has multiple JOINs: {has_multiple_joins} (should be False)")
if has_desc or has_multiple_joins:
    print("  ❌ BUG CONFIRMED!")
else:
    print("  ✓ Working correctly")
