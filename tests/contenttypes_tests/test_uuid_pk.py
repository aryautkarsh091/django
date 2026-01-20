"""
Tests for GenericForeignKey with UUID primary keys.
"""
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from .models import UUIDFoo, Bar


class GenericForeignKeyWithUUIDPrimaryKeyTests(TestCase):
    """
    Test that prefetch_related works correctly with GenericForeignKey
    when the related model uses a UUID primary key.
    """

    def test_direct_access_works(self):
        """
        Test that direct access to GenericForeignKey works with UUID primary key.
        """
        uuid_obj = UUIDFoo.objects.create(name='Test UUID Object')
        ct = ContentType.objects.get_for_model(UUIDFoo)

        bar_obj = Bar.objects.create(
            foo_content_type=ct,
            foo_object_id=str(uuid_obj.id)
        )

        # Direct access should work
        self.assertEqual(bar_obj.foo.name, 'Test UUID Object')
        self.assertEqual(bar_obj.foo.id, uuid_obj.id)

    def test_prefetch_related_with_uuid_pk(self):
        """
        Test prefetch_related with a GenericForeignKey pointing to a model
        with a UUID primary key.
        """
        uuid_obj = UUIDFoo.objects.create(name='Test UUID Object')
        ct = ContentType.objects.get_for_model(UUIDFoo)

        bar_obj = Bar.objects.create(
            foo_content_type=ct,
            foo_object_id=str(uuid_obj.id)
        )

        # Test prefetch_related (this is where the bug occurs)
        bar_objs = list(Bar.objects.prefetch_related('foo').all())

        # The prefetch should populate the foo attribute
        with self.assertNumQueries(0):
            # This should not be None
            fetched_obj = bar_objs[0].foo
            self.assertIsNotNone(fetched_obj,
                "prefetch_related should populate foo but it returned None")
            self.assertEqual(fetched_obj.name, 'Test UUID Object')
            self.assertEqual(fetched_obj.id, uuid_obj.id)

    def test_prefetch_related_with_uuid_pk_multiple_objects(self):
        """
        Test prefetch_related with multiple GenericForeignKey objects
        pointing to models with UUID primary keys.
        """
        # Create multiple instances
        uuid_obj1 = UUIDFoo.objects.create(name='Object 1')
        uuid_obj2 = UUIDFoo.objects.create(name='Object 2')
        uuid_obj3 = UUIDFoo.objects.create(name='Object 3')

        ct = ContentType.objects.get_for_model(UUIDFoo)

        bar_obj1 = Bar.objects.create(
            foo_content_type=ct,
            foo_object_id=str(uuid_obj1.id)
        )
        bar_obj2 = Bar.objects.create(
            foo_content_type=ct,
            foo_object_id=str(uuid_obj2.id)
        )
        bar_obj3 = Bar.objects.create(
            foo_content_type=ct,
            foo_object_id=str(uuid_obj3.id)
        )

        # Test prefetch_related with multiple objects
        bar_objs = list(Bar.objects.prefetch_related('foo').all())

        with self.assertNumQueries(0):
            # All foo objects should be prefetched and not None
            for i, bar_obj in enumerate(bar_objs, 1):
                self.assertIsNotNone(bar_obj.foo,
                    f"prefetch_related should populate foo for object {i}")
                self.assertEqual(bar_obj.foo.name, f'Object {i}')

    def test_prefetch_related_with_mixed_pk_types(self):
        """
        Test prefetch_related works with GenericForeignKey pointing to models
        with different primary key types (UUID and Integer).
        """
        from .models import Question

        # Create UUID-based object
        uuid_obj = UUIDFoo.objects.create(name='UUID Object')
        ct_uuid = ContentType.objects.get_for_model(UUIDFoo)

        bar_uuid = Bar.objects.create(
            foo_content_type=ct_uuid,
            foo_object_id=str(uuid_obj.id)
        )

        # Create integer-based object
        int_obj = Question.objects.create(text='Integer Object')
        ct_int = ContentType.objects.get_for_model(Question)

        bar_int = Bar.objects.create(
            foo_content_type=ct_int,
            foo_object_id=str(int_obj.id)
        )

        # Test prefetch_related with mixed types
        bar_objs = list(Bar.objects.prefetch_related('foo').order_by('id').all())

        with self.assertNumQueries(0):
            # Both should be prefetched correctly
            self.assertIsNotNone(bar_objs[0].foo)
            self.assertEqual(bar_objs[0].foo.name, 'UUID Object')

            self.assertIsNotNone(bar_objs[1].foo)
            self.assertEqual(bar_objs[1].foo.text, 'Integer Object')
