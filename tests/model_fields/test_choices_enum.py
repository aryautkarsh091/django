from django.test import TestCase

from .models import (
    IntegerChoicesModel, MyIntegerChoices, MyTextChoices, TextChoicesModel,
)


class TextChoicesTests(TestCase):
    def test_created_object_with_textchoices_is_str(self):
        """
        When creating a model instance with a TextChoices enum value,
        the field value should be converted to a string, not remain as enum.
        """
        obj = TextChoicesModel.objects.create(my_str_value=MyTextChoices.FIRST_CHOICE)
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, 'first')
        self.assertEqual(str(obj.my_str_value), 'first')

    def test_retrieved_object_with_textchoices_is_str(self):
        """
        When retrieving a model instance from the database,
        the field value should be a string.
        """
        TextChoicesModel.objects.create(my_str_value=MyTextChoices.FIRST_CHOICE)
        obj = TextChoicesModel.objects.last()
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, 'first')
        self.assertEqual(str(obj.my_str_value), 'first')

    def test_textchoices_assignment_after_creation(self):
        """
        When assigning a TextChoices enum value to a field after creation,
        it should be converted to a string.
        """
        obj = TextChoicesModel.objects.create(my_str_value=MyTextChoices.FIRST_CHOICE)
        obj.my_str_value = MyTextChoices.SECOND_CHOICE
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, 'second')
        obj.save()
        obj.refresh_from_db()
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, 'second')

    def test_textchoices_string_value_unchanged(self):
        """
        When assigning a plain string value (not enum), it should work normally.
        """
        obj = TextChoicesModel.objects.create(my_str_value='first')
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, 'first')

    def test_textchoices_init_with_enum(self):
        """
        When initializing a model instance with a TextChoices enum value,
        the field value should be converted to a string.
        """
        obj = TextChoicesModel(my_str_value=MyTextChoices.FIRST_CHOICE)
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, 'first')


class IntegerChoicesTests(TestCase):
    def test_created_object_with_integerchoices_is_int(self):
        """
        When creating a model instance with an IntegerChoices enum value,
        the field value should be converted to an int, not remain as enum.
        """
        obj = IntegerChoicesModel.objects.create(my_int_value=MyIntegerChoices.FIRST)
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 1)
        self.assertEqual(str(obj.my_int_value), '1')

    def test_retrieved_object_with_integerchoices_is_int(self):
        """
        When retrieving a model instance from the database,
        the field value should be an int.
        """
        IntegerChoicesModel.objects.create(my_int_value=MyIntegerChoices.FIRST)
        obj = IntegerChoicesModel.objects.last()
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 1)
        self.assertEqual(str(obj.my_int_value), '1')

    def test_integerchoices_assignment_after_creation(self):
        """
        When assigning an IntegerChoices enum value to a field after creation,
        it should be converted to an int.
        """
        obj = IntegerChoicesModel.objects.create(my_int_value=MyIntegerChoices.FIRST)
        obj.my_int_value = MyIntegerChoices.SECOND
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 2)
        obj.save()
        obj.refresh_from_db()
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 2)

    def test_integerchoices_int_value_unchanged(self):
        """
        When assigning a plain int value (not enum), it should work normally.
        """
        obj = IntegerChoicesModel.objects.create(my_int_value=1)
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 1)

    def test_integerchoices_init_with_enum(self):
        """
        When initializing a model instance with an IntegerChoices enum value,
        the field value should be converted to an int.
        """
        obj = IntegerChoicesModel(my_int_value=MyIntegerChoices.FIRST)
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 1)
