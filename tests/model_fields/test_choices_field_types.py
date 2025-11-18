"""
Tests for TextChoices and IntegerChoices field type consistency.
This test ensures that field values have consistent types whether the instance
is freshly created or retrieved from the database.
"""
from django.db import models
from django.test import TestCase
from django.utils.translation import gettext_lazy as _


class MyTextChoices(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice, it is")
    SECOND_CHOICE = "second", _("The second choice, it is")


class MyIntegerChoices(models.IntegerChoices):
    ONE = 1, _("First")
    TWO = 2, _("Second")
    THREE = 3, _("Third")


class MyTextModel(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyTextChoices.choices)

    class Meta:
        app_label = 'model_fields'


class MyIntegerModel(models.Model):
    my_int_value = models.IntegerField(choices=MyIntegerChoices.choices)

    class Meta:
        app_label = 'model_fields'


class ChoicesFieldTypeTest(TestCase):
    """Test that TextChoices and IntegerChoices values have consistent types."""

    def test_textchoices_created_object_is_str(self):
        """Test that a freshly created object with TextChoices returns str."""
        my_object = MyTextModel(my_str_value=MyTextChoices.FIRST_CHOICE)
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "first")
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_textchoices_saved_object_is_str(self):
        """Test that a saved and retrieved object with TextChoices returns str."""
        MyTextModel.objects.create(my_str_value=MyTextChoices.FIRST_CHOICE)
        my_object = MyTextModel.objects.last()
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "first")
        self.assertEqual(str(my_object.my_str_value), "first")

    def test_textchoices_value_comparison(self):
        """Test that created and retrieved objects have the same value."""
        created_obj = MyTextModel(my_str_value=MyTextChoices.SECOND_CHOICE)
        MyTextModel.objects.create(my_str_value=MyTextChoices.SECOND_CHOICE)
        retrieved_obj = MyTextModel.objects.last()

        self.assertEqual(created_obj.my_str_value, retrieved_obj.my_str_value)
        self.assertEqual(str(created_obj.my_str_value), str(retrieved_obj.my_str_value))
        self.assertEqual(created_obj.my_str_value, "second")
        self.assertEqual(retrieved_obj.my_str_value, "second")

    def test_integerchoices_created_object_is_int(self):
        """Test that a freshly created object with IntegerChoices returns int."""
        my_object = MyIntegerModel(my_int_value=MyIntegerChoices.ONE)
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)
        self.assertEqual(int(my_object.my_int_value), 1)

    def test_integerchoices_saved_object_is_int(self):
        """Test that a saved and retrieved object with IntegerChoices returns int."""
        MyIntegerModel.objects.create(my_int_value=MyIntegerChoices.TWO)
        my_object = MyIntegerModel.objects.last()
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 2)
        self.assertEqual(int(my_object.my_int_value), 2)

    def test_integerchoices_value_comparison(self):
        """Test that created and retrieved objects have the same value."""
        created_obj = MyIntegerModel(my_int_value=MyIntegerChoices.THREE)
        MyIntegerModel.objects.create(my_int_value=MyIntegerChoices.THREE)
        retrieved_obj = MyIntegerModel.objects.last()

        self.assertEqual(created_obj.my_int_value, retrieved_obj.my_int_value)
        self.assertEqual(int(created_obj.my_int_value), int(retrieved_obj.my_int_value))
        self.assertEqual(created_obj.my_int_value, 3)
        self.assertEqual(retrieved_obj.my_int_value, 3)

    def test_textchoices_with_string_value(self):
        """Test that passing a string value directly also works."""
        my_object = MyTextModel(my_str_value="first")
        self.assertIsInstance(my_object.my_str_value, str)
        self.assertEqual(my_object.my_str_value, "first")

    def test_integerchoices_with_int_value(self):
        """Test that passing an int value directly also works."""
        my_object = MyIntegerModel(my_int_value=1)
        self.assertIsInstance(my_object.my_int_value, int)
        self.assertEqual(my_object.my_int_value, 1)

    def test_textchoices_none_value(self):
        """Test that None values are handled correctly."""
        class NullableTextModel(models.Model):
            my_str_value = models.CharField(
                max_length=10,
                choices=MyTextChoices.choices,
                null=True,
                blank=True
            )
            class Meta:
                app_label = 'model_fields'

        my_object = NullableTextModel(my_str_value=None)
        self.assertIsNone(my_object.my_str_value)

    def test_integerchoices_none_value(self):
        """Test that None values are handled correctly."""
        class NullableIntegerModel(models.Model):
            my_int_value = models.IntegerField(
                choices=MyIntegerChoices.choices,
                null=True,
                blank=True
            )
            class Meta:
                app_label = 'model_fields'

        my_object = NullableIntegerModel(my_int_value=None)
        self.assertIsNone(my_object.my_int_value)
