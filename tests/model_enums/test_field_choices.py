"""
Test for TextChoices/IntegerChoices field values having consistent types.
"""
from django.db import models
from django.test import SimpleTestCase


class MyTextChoice(models.TextChoices):
    FIRST_CHOICE = "first", "The first choice"
    SECOND_CHOICE = "second", "The second choice"


class MyIntChoice(models.IntegerChoices):
    FIRST = 1, "First"
    SECOND = 2, "Second"


class MyTextModel(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyTextChoice.choices)

    class Meta:
        app_label = 'model_enums'


class MyIntModel(models.Model):
    my_int_value = models.IntegerField(choices=MyIntChoice.choices)

    class Meta:
        app_label = 'model_enums'


class EnumFieldTypeTest(SimpleTestCase):
    """Test that enum field values are consistently converted to their base types."""

    def test_text_choice_created_object_is_str(self):
        """Newly created object should have str value, not enum."""
        my_object = MyTextModel(my_str_value=MyTextChoice.FIRST_CHOICE)
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertNotIsInstance(my_object.my_str_value, MyTextChoice)
        self.assertEqual(my_object.my_str_value, "first")
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_text_choice_direct_assignment_is_str(self):
        """Direct assignment should also convert to str."""
        my_object = MyTextModel()
        my_object.my_str_value = MyTextChoice.SECOND_CHOICE
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertNotIsInstance(my_object.my_str_value, MyTextChoice)
        self.assertEqual(my_object.my_str_value, "second")
        self.assertEqual(str(my_object.my_str_value), "second")

    def test_int_choice_created_object_is_int(self):
        """Newly created object should have int value, not enum."""
        my_object = MyIntModel(my_int_value=MyIntChoice.FIRST)
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertNotIsInstance(my_object.my_int_value, MyIntChoice)
        self.assertEqual(my_object.my_int_value, 1)
        self.assertEqual(str(my_object.my_int_value), "1")

    def test_int_choice_direct_assignment_is_int(self):
        """Direct assignment should also convert to int."""
        my_object = MyIntModel()
        my_object.my_int_value = MyIntChoice.SECOND
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertNotIsInstance(my_object.my_int_value, MyIntChoice)
        self.assertEqual(my_object.my_int_value, 2)
        self.assertEqual(str(my_object.my_int_value), "2")
