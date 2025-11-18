"""
Tests for TextChoices/IntegerChoices with model fields
"""
from django.test import TestCase

from .models import TextChoiceModel, IntegerChoiceModel


class EnumFieldTypeTests(TestCase):
    """Test that enum field values are consistently typed."""

    def test_textchoices_created_object_value_is_str(self):
        """Test that a TextChoices value is a str type on a created object."""
        obj = TextChoiceModel.objects.create(
            my_str_value=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        # The value should be a str, not an enum
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, "first")
        self.assertEqual(str(obj.my_str_value), "first")

    def test_textchoices_retrieved_object_value_is_str(self):
        """Test that a TextChoices value is a str type on a retrieved object."""
        TextChoiceModel.objects.create(
            my_str_value=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        obj = TextChoiceModel.objects.last()
        # The value should be a str, not an enum
        self.assertIsInstance(obj.my_str_value, str)
        self.assertEqual(obj.my_str_value, "first")
        self.assertEqual(str(obj.my_str_value), "first")

    def test_textchoices_value_type_consistency(self):
        """Test that TextChoices value type is consistent between created and retrieved."""
        created = TextChoiceModel.objects.create(
            my_str_value=TextChoiceModel.MyTextChoices.SECOND_CHOICE
        )
        retrieved = TextChoiceModel.objects.get(pk=created.pk)

        # Both should be str type
        self.assertIsInstance(created.my_str_value, str)
        self.assertIsInstance(retrieved.my_str_value, str)

        # Both should have the same value
        self.assertEqual(created.my_str_value, retrieved.my_str_value)
        self.assertEqual(str(created.my_str_value), str(retrieved.my_str_value))
        self.assertEqual(created.my_str_value, "second")

    def test_integerchoices_created_object_value_is_int(self):
        """Test that an IntegerChoices value is an int type on a created object."""
        obj = IntegerChoiceModel.objects.create(
            my_int_value=IntegerChoiceModel.MyIntegerChoices.FIRST
        )
        # The value should be an int, not an enum
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 1)
        self.assertEqual(int(obj.my_int_value), 1)

    def test_integerchoices_retrieved_object_value_is_int(self):
        """Test that an IntegerChoices value is an int type on a retrieved object."""
        IntegerChoiceModel.objects.create(
            my_int_value=IntegerChoiceModel.MyIntegerChoices.FIRST
        )
        obj = IntegerChoiceModel.objects.last()
        # The value should be an int, not an enum
        self.assertIsInstance(obj.my_int_value, int)
        self.assertEqual(obj.my_int_value, 1)
        self.assertEqual(int(obj.my_int_value), 1)

    def test_integerchoices_value_type_consistency(self):
        """Test that IntegerChoices value type is consistent between created and retrieved."""
        created = IntegerChoiceModel.objects.create(
            my_int_value=IntegerChoiceModel.MyIntegerChoices.SECOND
        )
        retrieved = IntegerChoiceModel.objects.get(pk=created.pk)

        # Both should be int type
        self.assertIsInstance(created.my_int_value, int)
        self.assertIsInstance(retrieved.my_int_value, int)

        # Both should have the same value
        self.assertEqual(created.my_int_value, retrieved.my_int_value)
        self.assertEqual(int(created.my_int_value), int(retrieved.my_int_value))
        self.assertEqual(created.my_int_value, 2)

    def test_textchoices_str_representation(self):
        """Test that str() of TextChoices value returns the primitive value."""
        obj = TextChoiceModel.objects.create(
            my_str_value=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        # str() should return "first", not "MyTextChoices.FIRST_CHOICE"
        self.assertEqual(str(obj.my_str_value), "first")
        self.assertNotIn("MyTextChoices", str(obj.my_str_value))
        self.assertNotIn("FIRST_CHOICE", str(obj.my_str_value))

    def test_textchoices_field_deletion_and_reload(self):
        """Test that deleting a field value and reloading works with TextChoices."""
        obj = TextChoiceModel.objects.create(
            my_str_value=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        # Modify the value
        obj.my_str_value = TextChoiceModel.MyTextChoices.SECOND_CHOICE
        self.assertEqual(obj.my_str_value, "second")

        # Delete the field to force reload from database
        del obj.my_str_value

        # Should reload the original value from database
        self.assertEqual(obj.my_str_value, "first")
        self.assertIsInstance(obj.my_str_value, str)

    def test_integerchoices_field_deletion_and_reload(self):
        """Test that deleting a field value and reloading works with IntegerChoices."""
        obj = IntegerChoiceModel.objects.create(
            my_int_value=IntegerChoiceModel.MyIntegerChoices.FIRST
        )
        # Modify the value
        obj.my_int_value = IntegerChoiceModel.MyIntegerChoices.SECOND
        self.assertEqual(obj.my_int_value, 2)

        # Delete the field to force reload from database
        del obj.my_int_value

        # Should reload the original value from database
        self.assertEqual(obj.my_int_value, 1)
        self.assertIsInstance(obj.my_int_value, int)
