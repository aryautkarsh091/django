import json

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import SimpleTestCase, TestCase
from django.test.utils import isolate_apps

from .models import Answer, Question, UUIDModel, UUIDTaggedItem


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

    def test_prefetch_related_with_uuid_pk(self):
        """
        Test that prefetch_related works correctly when the target model
        has a UUID primary key.
        """
        # Create instances with UUID primary keys
        uuid_obj1 = UUIDModel.objects.create(name='Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='Object 2')

        # Get the content type for UUIDModel
        ct = ContentType.objects.get_for_model(UUIDModel)

        # Create tagged items pointing to the UUID objects
        tag1 = UUIDTaggedItem.objects.create(
            tag='tag1',
            content_type=ct,
            object_id=str(uuid_obj1.id)
        )
        tag2 = UUIDTaggedItem.objects.create(
            tag='tag2',
            content_type=ct,
            object_id=str(uuid_obj2.id)
        )

        # Test prefetch_related - this should work correctly
        tags = UUIDTaggedItem.objects.filter(pk__in=[tag1.pk, tag2.pk]).prefetch_related('content_object')

        # Verify that the content_object is properly fetched
        tags_list = list(tags)
        self.assertEqual(tags_list[0].content_object, uuid_obj1)
        self.assertEqual(tags_list[1].content_object, uuid_obj2)
        self.assertIsNotNone(tags_list[0].content_object)
        self.assertIsNotNone(tags_list[1].content_object)

    def test_prefetch_related_with_mixed_pk_types(self):
        """
        Test that prefetch_related works correctly when prefetching multiple
        objects with different PK types (regular int and UUID).
        """
        # Create a question (which has an integer PK)
        question = Question.objects.create(text='Test question')

        # Create a UUID model instance
        uuid_obj = UUIDModel.objects.create(name='UUID Object')

        # Get content types
        question_ct = ContentType.objects.get_for_model(Question)
        uuid_ct = ContentType.objects.get_for_model(UUIDModel)

        # Create tagged items for both
        tag1 = UUIDTaggedItem.objects.create(
            tag='tag-question',
            content_type=question_ct,
            object_id=str(question.id)
        )
        tag2 = UUIDTaggedItem.objects.create(
            tag='tag-uuid',
            content_type=uuid_ct,
            object_id=str(uuid_obj.id)
        )

        # Test prefetch_related with mixed types
        tags = UUIDTaggedItem.objects.all().prefetch_related('content_object')
        tags_list = list(tags)

        # Find and verify each tag
        tag_question = next(t for t in tags_list if t.pk == tag1.pk)
        tag_uuid = next(t for t in tags_list if t.pk == tag2.pk)

        self.assertEqual(tag_question.content_object, question)
        self.assertEqual(tag_uuid.content_object, uuid_obj)
        self.assertIsNotNone(tag_question.content_object)
        self.assertIsNotNone(tag_uuid.content_object)
