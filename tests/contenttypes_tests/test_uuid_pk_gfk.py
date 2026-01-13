"""
Test for GenericForeignKey prefetch_related with UUID primary keys.
"""
import uuid

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from .models import ModelWithUUIDPK, ModelWithGFKToUUID


class GenericForeignKeyUUIDPKTests(TestCase):
    """
    Test that prefetch_related works correctly with GenericForeignKey
    when the related model uses a UUID field as primary key.

    Regression test for: https://github.com/justquick/django-activity-stream/issues/245
    """

    def test_prefetch_related_with_uuid_pk(self):
        """
        Test that prefetch_related works when GFK points to a model with UUID pk.
        """
        # Create test data
        uuid_obj = ModelWithUUIDPK.objects.create(name="Test Object")
        ct = ContentType.objects.get_for_model(ModelWithUUIDPK)

        gfk_obj = ModelWithGFKToUUID.objects.create(
            name="GFK Object",
            content_type=ct,
            object_id=str(uuid_obj.id)
        )

        # Test without prefetch_related - this should work
        gfk_obj_fresh = ModelWithGFKToUUID.objects.get(pk=gfk_obj.pk)
        self.assertEqual(gfk_obj_fresh.related_object.id, uuid_obj.id)
        self.assertEqual(gfk_obj_fresh.related_object.name, "Test Object")

        # Test with prefetch_related - this is the bug
        gfk_objects = ModelWithGFKToUUID.objects.all().prefetch_related('related_object')
        gfk_obj_prefetched = gfk_objects[0]

        # This should NOT be None - this is the bug we're fixing
        self.assertIsNotNone(gfk_obj_prefetched.related_object)
        self.assertEqual(gfk_obj_prefetched.related_object.id, uuid_obj.id)
        self.assertEqual(gfk_obj_prefetched.related_object.name, "Test Object")

    def test_prefetch_related_with_uuid_pk_multiple_objects(self):
        """
        Test prefetch_related with multiple objects pointing to UUID pk models.
        """
        # Create multiple UUID objects
        uuid_obj1 = ModelWithUUIDPK.objects.create(name="UUID Object 1")
        uuid_obj2 = ModelWithUUIDPK.objects.create(name="UUID Object 2")
        uuid_obj3 = ModelWithUUIDPK.objects.create(name="UUID Object 3")

        ct = ContentType.objects.get_for_model(ModelWithUUIDPK)

        # Create GFK objects pointing to them
        gfk1 = ModelWithGFKToUUID.objects.create(
            name="Points to UUID 1",
            content_type=ct,
            object_id=str(uuid_obj1.id)
        )
        gfk2 = ModelWithGFKToUUID.objects.create(
            name="Points to UUID 2",
            content_type=ct,
            object_id=str(uuid_obj2.id)
        )
        gfk3 = ModelWithGFKToUUID.objects.create(
            name="Points to UUID 3",
            content_type=ct,
            object_id=str(uuid_obj3.id)
        )

        # Prefetch all related objects
        gfk_objects = list(ModelWithGFKToUUID.objects.all().prefetch_related('related_object'))

        # All should have their related objects properly loaded
        self.assertEqual(len(gfk_objects), 3)

        for gfk_obj in gfk_objects:
            self.assertIsNotNone(gfk_obj.related_object)
            self.assertIsInstance(gfk_obj.related_object.id, uuid.UUID)

        # Verify specific mappings
        gfk1_prefetched = [obj for obj in gfk_objects if obj.id == gfk1.id][0]
        self.assertEqual(gfk1_prefetched.related_object.id, uuid_obj1.id)
        self.assertEqual(gfk1_prefetched.related_object.name, "UUID Object 1")

        gfk2_prefetched = [obj for obj in gfk_objects if obj.id == gfk2.id][0]
        self.assertEqual(gfk2_prefetched.related_object.id, uuid_obj2.id)
        self.assertEqual(gfk2_prefetched.related_object.name, "UUID Object 2")

        gfk3_prefetched = [obj for obj in gfk_objects if obj.id == gfk3.id][0]
        self.assertEqual(gfk3_prefetched.related_object.id, uuid_obj3.id)
        self.assertEqual(gfk3_prefetched.related_object.name, "UUID Object 3")

    def test_prefetch_related_uuid_different_content_types(self):
        """
        Test that prefetch_related works with UUIDs and different content types.
        """
        # Create UUID object
        uuid_obj = ModelWithUUIDPK.objects.create(name="UUID Object")
        # Create regular integer PK object (using Question model)
        from .models import Question
        question = Question.objects.create(text="Regular question")

        uuid_ct = ContentType.objects.get_for_model(ModelWithUUIDPK)
        question_ct = ContentType.objects.get_for_model(Question)

        # Create GFK objects pointing to both types
        gfk_uuid = ModelWithGFKToUUID.objects.create(
            name="Points to UUID",
            content_type=uuid_ct,
            object_id=str(uuid_obj.id)
        )
        gfk_int = ModelWithGFKToUUID.objects.create(
            name="Points to Integer",
            content_type=question_ct,
            object_id=str(question.id)
        )

        # Prefetch both
        gfk_objects = list(
            ModelWithGFKToUUID.objects.all()
            .order_by('id')
            .prefetch_related('related_object')
        )

        # Both should have their related objects loaded correctly
        self.assertEqual(len(gfk_objects), 2)

        # Find the corresponding objects
        gfk_uuid_prefetched = [obj for obj in gfk_objects if obj.id == gfk_uuid.id][0]
        gfk_int_prefetched = [obj for obj in gfk_objects if obj.id == gfk_int.id][0]

        # Verify UUID GFK works
        self.assertIsNotNone(gfk_uuid_prefetched.related_object)
        self.assertEqual(gfk_uuid_prefetched.related_object.id, uuid_obj.id)
        self.assertEqual(gfk_uuid_prefetched.related_object.name, "UUID Object")

        # Verify integer PK GFK still works
        self.assertIsNotNone(gfk_int_prefetched.related_object)
        self.assertEqual(gfk_int_prefetched.related_object.id, question.id)
        self.assertEqual(gfk_int_prefetched.related_object.text, "Regular question")
