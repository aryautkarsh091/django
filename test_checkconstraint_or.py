"""Test script to reproduce the CheckConstraint OR operator issue."""
import os
import sys
import django
from django.conf import settings
from django.db import models, connection

# Configure Django settings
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
        ],
        SECRET_KEY='test-secret-key',
    )
    django.setup()

from django.db import migrations
from django.db.backends.sqlite3.schema import DatabaseSchemaEditor

# Define the test model
class TestConstraint(models.Model):
    field_1 = models.IntegerField(blank=True, null=True)
    flag = models.BooleanField(blank=False, null=False)
    
    class Meta:
        app_label = 'test_app'
        db_table = 'test_checkconstraint'
        constraints = [
            models.CheckConstraint(
                check=models.Q(flag__exact=True, field_1__isnull=False) |
                      models.Q(flag__exact=False),
                name='field_1_has_value_if_flag_set'
            ),
        ]

# Test the constraint SQL generation
print("Testing CheckConstraint with OR operator...")
print("=" * 70)

# Create a schema editor
with connection.cursor() as cursor:
    schema_editor = DatabaseSchemaEditor(connection)
    
    # Get the constraint
    constraint = TestConstraint._meta.constraints[0]
    
    # Generate the SQL
    check_sql = constraint._get_check_sql(TestConstraint, schema_editor)
    
    print("Generated CHECK constraint SQL:")
    print(check_sql)
    print()
    
    # Check if it contains table name prefixes
    if 'test_checkconstraint' in check_sql or '"test_checkconstraint".' in check_sql:
        print("❌ ISSUE FOUND: SQL contains fully qualified table name!")
        print("   This will cause 'no such column' errors during table rename operations.")
    else:
        print("✓ SQL looks correct - no table name prefixes found")
    
    print()
    print("Expected SQL (without table prefixes):")
    print('(("field_1" IS NOT NULL AND "flag" = 1) OR "flag" = 0)')
    
print("=" * 70)
