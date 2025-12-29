"""
Test script to reproduce the issue where migration crashes
when deleting index_together if there's a unique_together on the same fields.
"""
from django.db import connection
from django.db import models
from django.apps.registry import Apps

# Create a separate Apps instance for testing
test_apps = Apps()


class TestModel(models.Model):
    """Model with both index_together and unique_together on the same fields"""
    field1 = models.CharField(max_length=100)
    field2 = models.CharField(max_length=100)

    class Meta:
        apps = test_apps
        app_label = 'test_app'
        index_together = [['field1', 'field2']]
        unique_together = [['field1', 'field2']]


class TestModelWithoutIndex(models.Model):
    """Same model but without index_together"""
    field1 = models.CharField(max_length=100)
    field2 = models.CharField(max_length=100)

    class Meta:
        apps = test_apps
        app_label = 'test_app'
        unique_together = [['field1', 'field2']]


def test_remove_index_together_with_unique_together():
    """
    Test that removing index_together works when unique_together exists on same fields.

    This reproduces the bug described in the issue where:
    1. A model has both index_together and unique_together on the same fields
    2. Trying to remove index_together causes a ValueError
    """
    print("Testing removal of index_together when unique_together exists...")

    # Create table with both index_together and unique_together
    with connection.schema_editor() as editor:
        editor.create_model(TestModel)

    print("Created model with both index_together and unique_together")

    # List all constraints to see what we have
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(cursor, TestModel._meta.db_table)

    print(f"\nConstraints after creation:")
    for name, info in constraints.items():
        print(f"  {name}: columns={info['columns']}, unique={info['unique']}, index={info['index']}")

    # Now try to alter to remove index_together
    print("\nAttempting to remove index_together...")
    try:
        with connection.schema_editor() as editor:
            editor.alter_index_together(
                TestModel,
                old_index_together=[['field1', 'field2']],
                new_index_together=[]
            )
        print("SUCCESS: index_together removed without error")
    except ValueError as e:
        print(f"ERROR: {e}")
        raise
    finally:
        # Cleanup
        with connection.schema_editor() as editor:
            editor.delete_model(TestModel)
        print("\nCleaned up test model")


if __name__ == '__main__':
    test_remove_index_together_with_unique_together()
