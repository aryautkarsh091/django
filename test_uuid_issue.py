"""
Test to reproduce the issue with UUIDField default and explicit pk value.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

django.setup()

from uuid import uuid4
from django.db import models
from django.test import TestCase
from django.db import connection

# Create a test model
class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)

    class Meta:
        app_label = 'test_uuid'

# Create the table
with connection.schema_editor() as schema_editor:
    schema_editor.create_model(Sample)

try:
    # Test case from the issue description
    print("Test 1: Create an object, then create another with same pk")
    s0 = Sample.objects.create()
    print(f"Created s0 with pk={s0.pk}, name='{s0.name}'")

    s1 = Sample(pk=s0.pk, name='Test 1')
    print(f"Created s1 instance with pk={s1.pk}, name='{s1.name}' (not saved yet)")

    # This should do an UPDATE, not an INSERT
    print("Calling s1.save()...")
    s1.save()
    print(f"Saved s1 successfully")

    # Verify the update happened
    s0.refresh_from_db()
    print(f"After refresh, s0: pk={s0.pk}, name='{s0.name}'")

    # Check that there's only one object
    count = Sample.objects.count()
    print(f"Total Sample objects: {count}")

    if count == 1 and s0.name == 'Test 1':
        print("✓ Test PASSED: Update worked correctly")
    else:
        print("✗ Test FAILED: Expected 1 object with name='Test 1'")

except Exception as e:
    print(f"✗ Test FAILED with exception: {e}")
    import traceback
    traceback.print_exc()
finally:
    # Clean up
    with connection.schema_editor() as schema_editor:
        schema_editor.delete_model(Sample)
