"""
Test script to reproduce the UUID + GenericForeignKey prefetch_related issue.
"""
import os
import sys
import uuid
import django

# Setup Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
sys.path.insert(0, os.path.dirname(__file__))

django.setup()

from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.test.utils import setup_test_environment, teardown_test_environment


# Create test models
class Foo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'test_uuid_gfk'


class Bar(models.Model):
    foo_content_type = models.ForeignKey(
        ContentType,
        related_name='bar_actor',
        on_delete=models.CASCADE,
        db_index=True
    )
    foo_object_id = models.CharField(max_length=255, db_index=True)
    foo = GenericForeignKey('foo_content_type', 'foo_object_id')
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'test_uuid_gfk'


def test_uuid_gfk_prefetch():
    """Test that prefetch_related works with GenericForeignKey pointing to UUID pk model."""
    from django.db import connection
    from django.test.utils import setup_test_environment

    # Create tables
    with connection.schema_editor() as schema_editor:
        schema_editor.create_model(Foo)
        schema_editor.create_model(Bar)

    try:
        # Create test data
        foo_instance = Foo.objects.create(name='Test Foo')
        print(f"Created Foo with UUID id: {foo_instance.id} (type: {type(foo_instance.id)})")

        bar_instance = Bar.objects.create(
            foo_content_type=ContentType.objects.get_for_model(Foo),
            foo_object_id=str(foo_instance.id),
            name='Test Bar'
        )
        print(f"Created Bar with foo_object_id: {bar_instance.foo_object_id} (type: {type(bar_instance.foo_object_id)})")

        # Test without prefetch_related
        print("\n--- Testing without prefetch_related ---")
        bar_no_prefetch = Bar.objects.get(id=bar_instance.id)
        print(f"bar.foo (no prefetch): {bar_no_prefetch.foo}")
        print(f"bar.foo.name: {bar_no_prefetch.foo.name if bar_no_prefetch.foo else 'None'}")

        # Test with prefetch_related (this is where the bug occurs)
        print("\n--- Testing with prefetch_related ---")
        bars_with_prefetch = Bar.objects.all().prefetch_related('foo')
        for bar in bars_with_prefetch:
            print(f"bar.foo (with prefetch): {bar.foo}")
            print(f"bar.foo.name: {bar.foo.name if bar.foo else 'FAILS: Returns None!'}")

            if bar.foo is None:
                print("\n!!! BUG REPRODUCED: prefetch_related returns None for UUID GFK !!!")
                return False

        print("\n✓ Test passed!")
        return True

    finally:
        # Clean up tables
        with connection.schema_editor() as schema_editor:
            schema_editor.delete_model(Bar)
            schema_editor.delete_model(Foo)


if __name__ == '__main__':
    setup_test_environment()
    try:
        result = test_uuid_gfk_prefetch()
        sys.exit(0 if result else 1)
    finally:
        teardown_test_environment()
