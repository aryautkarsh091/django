import json

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import SimpleTestCase, TestCase
from django.test.utils import isolate_apps

from .models import Answer, Question, UUIDModel, UUIDTag


@isolate_apps('contenttypes_tests')
class GenericForeignKeyTests(SimpleTestCase):

    def test_str(self):
        class Model(models.Model):
            field = GenericForeignKey()
        self.assertEqual(str(Model.field), 'contenttypes_tests.Model.field')

    def test_get_content_type_no_arguments(self):
        with self.assertRaisesMessage(Exception, 'Impossible arguments to GFK.get_content_type!'):
            Answer.question.get_content_type()

    def test_incorrect_get_prefetch_queryset_arguments(self):
        with self.assertRaisesMessage(ValueError, "Custom queryset can't be used for this lookup."):
            Answer.question.get_prefetch_queryset(Answer.objects.all(), Answer.objects.all())


class GenericRelationTests(TestCase):

    def test_value_to_string(self):
        question = Question.objects.create(text='test')
        answer1 = Answer.objects.create(question=question)
        answer2 = Answer.objects.create(question=question)
        result = json.loads(Question.answer_set.field.value_to_string(question))
        self.assertCountEqual(result, [answer1.pk, answer2.pk])


class GenericForeignKeyWithUUIDTests(TestCase):
    """Test that GenericForeignKey works correctly with UUID primary keys."""

    def test_prefetch_related_with_uuid_pk(self):
        """Test that prefetch_related works with UUID primary keys."""
        # Create objects with UUID primary keys
        obj1 = UUIDModel.objects.create(title='Object 1')
        obj2 = UUIDModel.objects.create(title='Object 2')

        # Create tags pointing to these objects (object_id is CharField)
        tag1 = UUIDTag.objects.create(
            content_type=ContentType.objects.get_for_model(UUIDModel),
            object_id=str(obj1.id),
            tag='tag1'
        )
        tag2 = UUIDTag.objects.create(
            content_type=ContentType.objects.get_for_model(UUIDModel),
            object_id=str(obj2.id),
            tag='tag2'
        )

        # Test that prefetch_related correctly resolves the GenericForeignKey
        with self.assertNumQueries(2):  # 1 for tags, 1 for UUIDModel
            tags = list(UUIDTag.objects.prefetch_related('content_object'))

        # Verify content_objects are correctly resolved (not None)
        with self.assertNumQueries(0):
            self.assertIsNotNone(tags[0].content_object)
            self.assertIsNotNone(tags[1].content_object)
            self.assertEqual(tags[0].content_object.id, obj1.id)
            self.assertEqual(tags[1].content_object.id, obj2.id)
            self.assertEqual(tags[0].content_object.title, 'Object 1')
            self.assertEqual(tags[1].content_object.title, 'Object 2')

    def test_gfk_without_prefetch_with_uuid_pk(self):
        """Test that GenericForeignKey works without prefetch_related."""
        obj = UUIDModel.objects.create(title='Test Object')
        tag = UUIDTag.objects.create(
            content_type=ContentType.objects.get_for_model(UUIDModel),
            object_id=str(obj.id),
            tag='test'
        )

        # Retrieve the tag and access content_object (should work)
        retrieved_tag = UUIDTag.objects.get(pk=tag.pk)
        self.assertIsNotNone(retrieved_tag.content_object)
        self.assertEqual(retrieved_tag.content_object.id, obj.id)
        self.assertEqual(retrieved_tag.content_object.title, 'Test Object')
