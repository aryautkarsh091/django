import json

from django.contrib.contenttypes.fields import GenericForeignKey
from django.db import models
from django.test import SimpleTestCase, TestCase
from django.test.utils import isolate_apps

from .models import Answer, ModelWithGFKToUUID, Question, UUIDModel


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
        Test that prefetch_related works correctly with GenericForeignKey
        when the related model uses a UUID field as primary key.
        Regression test for issue where prefetch_related returned None
        for GFK fields pointing to models with UUID PKs.
        """
        # Create UUIDModel instances
        uuid_obj1 = UUIDModel.objects.create(name='UUID Object 1')
        uuid_obj2 = UUIDModel.objects.create(name='UUID Object 2')

        # Create ModelWithGFKToUUID instances pointing to UUIDModel instances
        gfk_obj1 = ModelWithGFKToUUID.objects.create(
            content_object=uuid_obj1,
            name='GFK Object 1'
        )
        gfk_obj2 = ModelWithGFKToUUID.objects.create(
            content_object=uuid_obj2,
            name='GFK Object 2'
        )

        # Test prefetch_related
        objs = list(ModelWithGFKToUUID.objects.all().prefetch_related('content_object'))

        # Verify that content_object is properly loaded and not None
        self.assertEqual(objs[0].content_object, uuid_obj1)
        self.assertEqual(objs[1].content_object, uuid_obj2)
        self.assertEqual(objs[0].content_object.name, 'UUID Object 1')
        self.assertEqual(objs[1].content_object.name, 'UUID Object 2')

        # Verify that the prefetch cache is actually being used
        with self.assertNumQueries(0):
            # Accessing content_object should not trigger additional queries
            # since they were prefetched
            _ = objs[0].content_object.name
            _ = objs[1].content_object.name

    def test_prefetch_related_mixed_types(self):
        """
        Test that prefetch_related works with GFK pointing to models with
        different primary key types (UUID vs integer).
        """
        # Create mixed type objects
        uuid_obj = UUIDModel.objects.create(name='UUID Object')
        question_obj = Question.objects.create(text='Question Object')

        # Create GFK objects pointing to both types
        gfk_to_uuid = ModelWithGFKToUUID.objects.create(
            content_object=uuid_obj,
            name='GFK to UUID'
        )
        gfk_to_question = ModelWithGFKToUUID.objects.create(
            content_object=question_obj,
            name='GFK to Question'
        )

        # Test prefetch_related on mixed types
        objs = list(ModelWithGFKToUUID.objects.all().prefetch_related('content_object'))

        # Verify both types work correctly
        uuid_gfk = [o for o in objs if o.name == 'GFK to UUID'][0]
        question_gfk = [o for o in objs if o.name == 'GFK to Question'][0]

        self.assertEqual(uuid_gfk.content_object, uuid_obj)
        self.assertEqual(question_gfk.content_object, question_obj)
        self.assertIsInstance(uuid_gfk.content_object, UUIDModel)
        self.assertIsInstance(question_gfk.content_object, Question)
