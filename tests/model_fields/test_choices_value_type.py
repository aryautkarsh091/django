from django.test import TestCase
from .models import MyObject, MyChoice, MyIntObject, MyIntChoice


class TextChoicesValueTypeTest(TestCase):
    def test_created_object_is_str(self):
        """Test that a freshly created object has str value for TextChoices field."""
        my_object = MyObject.objects.create(my_str_value=MyChoice.FIRST_CHOICE)
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_retrieved_object_is_str(self):
        """Test that a retrieved object has str value for TextChoices field."""
        MyObject.objects.create(my_str_value=MyChoice.FIRST_CHOICE)
        my_object = MyObject.objects.last()
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(str(my_object.my_str_value), "first")


class IntegerChoicesValueTypeTest(TestCase):
    def test_created_object_is_int(self):
        """Test that a freshly created object has int value for IntegerChoices field."""
        my_object = MyIntObject.objects.create(my_int_value=MyIntChoice.FIRST)
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)

    def test_retrieved_object_is_int(self):
        """Test that a retrieved object has int value for IntegerChoices field."""
        MyIntObject.objects.create(my_int_value=MyIntChoice.FIRST)
        my_object = MyIntObject.objects.last()
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)
