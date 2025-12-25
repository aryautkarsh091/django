#!/usr/bin/env python
"""
Test script to verify that delete() clears PKs for models without dependencies.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

django.setup()

from django.db import models

# Create a simple model with no dependencies
class SimpleModel(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'test_app'

# Create the table
from django.db import connection
with connection.schema_editor() as schema_editor:
    schema_editor.create_model(SimpleModel)

# Test the bug
print("Creating instance...")
instance = SimpleModel.objects.create(name="test")
pk = instance.pk
print(f"Instance created with pk={pk}")

print("\nDeleting instance...")
result = instance.delete()
print(f"Delete result: {result}")

print(f"\nAfter delete, instance.pk = {instance.pk}")
if instance.pk is None:
    print("✓ PASS: PK was cleared to None")
else:
    print(f"✗ FAIL: PK was not cleared, still has value: {instance.pk}")

# Cleanup
with connection.schema_editor() as schema_editor:
    schema_editor.delete_model(SimpleModel)
