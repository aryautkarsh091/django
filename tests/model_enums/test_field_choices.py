"""
Test that TextChoices and IntegerChoices values work correctly with model fields.
"""
from django.test import TestCase

from .models import MyIntChoice, MyIntModel, MyTextChoice, MyTextModel


class ChoicesFieldValueTests(TestCase):
    """Test that field values are properly converted to the underlying type."""

    def test_textchoices_created_object_is_str(self):
        """Test that a freshly created object with TextChoices has str values."""
        my_object = MyTextModel(my_str_value=MyTextChoice.FIRST_CHOICE)
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "first")
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_textchoices_saved_object_is_str(self):
        """Test that a saved object with TextChoices has str values."""
        my_object = MyTextModel.objects.create(my_str_value=MyTextChoice.FIRST_CHOICE)
        my_object.refresh_from_db()
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "first")
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_textchoices_retrieved_object_is_str(self):
        """Test that a retrieved object with TextChoices has str values."""
        MyTextModel.objects.create(my_str_value=MyTextChoice.FIRST_CHOICE)
        my_object = MyTextModel.objects.last()
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "first")
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_integerchoices_created_object_is_int(self):
        """Test that a freshly created object with IntegerChoices has int values."""
        my_object = MyIntModel(my_int_value=MyIntChoice.FIRST)
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)

    def test_integerchoices_saved_object_is_int(self):
        """Test that a saved object with IntegerChoices has int values."""
        my_object = MyIntModel.objects.create(my_int_value=MyIntChoice.FIRST)
        my_object.refresh_from_db()
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)

    def test_integerchoices_retrieved_object_is_int(self):
        """Test that a retrieved object with IntegerChoices has int values."""
        MyIntModel.objects.create(my_int_value=MyIntChoice.FIRST)
        my_object = MyIntModel.objects.last()
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)

    def test_textchoices_assignment_converts_to_str(self):
        """Test that assigning a TextChoices enum converts to str."""
        my_object = MyTextModel()
        my_object.my_str_value = MyTextChoice.SECOND_CHOICE
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "second")

    def test_integerchoices_assignment_converts_to_int(self):
        """Test that assigning an IntegerChoices enum converts to int."""
        my_object = MyIntModel()
        my_object.my_int_value = MyIntChoice.SECOND
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 2)
