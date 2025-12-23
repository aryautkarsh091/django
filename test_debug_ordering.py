"""
Debug script to understand the ordering logic
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
sys.path.insert(0, os.path.dirname(__file__))

django.setup()

from django.db import models
from django.db.models.constants import LOOKUP_SEP

# Define test models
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

# Monkey patch to debug
from django.db.models.sql import compiler

original_find_ordering_name = compiler.SQLCompiler.find_ordering_name

def debug_find_ordering_name(self, name, opts, alias=None, default_order='ASC', already_seen=None):
    print(f"\n=== find_ordering_name called ===")
    print(f"  name (full path): {name}")
    print(f"  opts.model: {opts.model.__name__}")

    # Extract pieces
    name_no_order = name.lstrip('-')
    pieces = name_no_order.split(LOOKUP_SEP)
    print(f"  pieces: {pieces}")

    # Get the field
    from django.db.models.sql.query import JoinInfo
    field_info = self.query.setup_joins(pieces, opts, alias or self.query.get_initial_alias())
    field = field_info.final_field

    print(f"  field: {field}")
    print(f"  field.name: {field.name if hasattr(field, 'name') else 'N/A'}")
    print(f"  field.attname: {field.attname if hasattr(field, 'attname') else 'N/A'}")
    print(f"  field.is_relation: {field.is_relation if hasattr(field, 'is_relation') else 'N/A'}")

    # Check the condition
    if hasattr(field, 'is_relation') and hasattr(field, 'attname'):
        attname_check = field.attname != name_no_order
        print(f"  Condition check: field.attname ({field.attname}) != name ({name_no_order}) = {attname_check}")
        print(f"  Will apply default ordering: {field.is_relation and opts.ordering and attname_check}")

    return original_find_ordering_name(self, name, opts, alias, default_order, already_seen)

compiler.SQLCompiler.find_ordering_name = debug_find_ordering_name

# Test
print("Testing order_by('record__root_id'):")
qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
qs = qs.order_by("record__root_id")
str(qs.query)

print("\n\nTesting order_by('record__root__id'):")
qs = TwoModel.objects.filter(record__oneval__in=[1,2,3])
qs = qs.order_by("record__root__id")
str(qs.query)
