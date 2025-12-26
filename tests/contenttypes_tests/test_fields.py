import json

from django.contrib.contenttypes.fields import GenericForeignKey
from django.db import models
from django.test import SimpleTestCase, TestCase
from django.test.utils import isolate_apps

from .models import Answer, ModelWithGFKToUUID, ModelWithUUID, Question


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
        Test that prefetch_related works correctly when the related model
        uses a UUID field as primary key.
        """
        # Create models with UUID primary keys
        uuid_obj1 = ModelWithUUID.objects.create(name='Object 1')
        uuid_obj2 = ModelWithUUID.objects.create(name='Object 2')

        # Create GFK instances pointing to UUID models
        gfk1 = ModelWithGFKToUUID.objects.create(content_object=uuid_obj1)
        gfk2 = ModelWithGFKToUUID.objects.create(content_object=uuid_obj2)

        # Fetch with prefetch_related
        qs = ModelWithGFKToUUID.objects.all().prefetch_related('content_object')
        results = list(qs)

        # The content_object should be properly prefetched and not None
        self.assertEqual(results[0].content_object, uuid_obj1)
        self.assertEqual(results[1].content_object, uuid_obj2)
        self.assertEqual(results[0].content_object.name, 'Object 1')
        self.assertEqual(results[1].content_object.name, 'Object 2')
