"""
Test for TextChoices/IntegerChoices field value type consistency.
"""
from django.db import models
from django.test import TestCase


class MyTextChoice(models.TextChoices):
    FIRST_CHOICE = "first", "The first choice"
    SECOND_CHOICE = "second", "The second choice"


class MyIntChoice(models.IntegerChoices):
    FIRST = 1, "First"
    SECOND = 2, "Second"


class MyTextModel(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyTextChoice.choices)

    class Meta:
        app_label = 'model_fields'


class MyIntModel(models.Model):
    my_int_value = models.IntegerField(choices=MyIntChoice.choices)

    class Meta:
        app_label = 'model_fields'


class ChoicesEnumTest(TestCase):
    """
    Test that field values with TextChoices/IntegerChoices have consistent types
    between created and retrieved instances.
    """

    def test_textchoices_value_type_consistency(self):
        """
        Test that TextChoices field values maintain consistent type
        between creation and retrieval.
        """
        # Create an instance with enum value
        obj1 = MyTextModel.objects.create(my_str_value=MyTextChoice.FIRST_CHOICE)

        # At creation, value should be str type (not the enum)
        self.assertIsInstance(obj1.my_str_value, str)
        self.assertEqual(obj1.my_str_value, "first")
        self.assertEqual(str(obj1.my_str_value), "first")

        # Retrieve from database
        obj2 = MyTextModel.objects.get(pk=obj1.pk)

        # After retrieval, value should also be str type
        self.assertIsInstance(obj2.my_str_value, str)
        self.assertEqual(obj2.my_str_value, "first")
        self.assertEqual(str(obj2.my_str_value), "first")

        # Types should match
        self.assertEqual(type(obj1.my_str_value), type(obj2.my_str_value))

    def test_integerchoices_value_type_consistency(self):
        """
        Test that IntegerChoices field values maintain consistent type
        between creation and retrieval.
        """
        # Create an instance with enum value
        obj1 = MyIntModel.objects.create(my_int_value=MyIntChoice.FIRST)

        # At creation, value should be int type (not the enum)
        self.assertIsInstance(obj1.my_int_value, int)
        self.assertEqual(obj1.my_int_value, 1)

        # Retrieve from database
        obj2 = MyIntModel.objects.get(pk=obj1.pk)

        # After retrieval, value should also be int type
        self.assertIsInstance(obj2.my_int_value, int)
        self.assertEqual(obj2.my_int_value, 1)

        # Types should match
        self.assertEqual(type(obj1.my_int_value), type(obj2.my_int_value))

    def test_textchoices_string_representation(self):
        """
        Test that str() returns the value, not the enum representation.
        This is the key issue reported - str(enum) should return "first",
        not "MyTextChoice.FIRST_CHOICE".
        """
        obj = MyTextModel.objects.create(my_str_value=MyTextChoice.FIRST_CHOICE)

        # The string representation should be the value
        self.assertEqual(str(obj.my_str_value), "first")
        # Not the enum representation
        self.assertNotEqual(str(obj.my_str_value), "MyTextChoice.FIRST_CHOICE")
