"""
Tests for TextChoices and IntegerChoices enum value type consistency.
"""
from django.test import TestCase

from .models import IntegerChoiceModel, TextChoiceModel


class TextChoicesEnumValueTypeTests(TestCase):
    """Tests that TextChoices field values have consistent types."""

    def test_created_object_returns_str_value(self):
        """Test that a newly created object returns the string value, not the enum."""
        obj = TextChoiceModel.objects.create(
            text_choice=TextChoiceModel.MyTextChoices.FIRST
        )
        # The value should be a plain string, not an enum member
        self.assertIsInstance(obj.text_choice, str)
        self.assertEqual(obj.text_choice, 'first')
        self.assertEqual(str(obj.text_choice), 'first')

    def test_retrieved_object_returns_str_value(self):
        """Test that a retrieved object returns the string value."""
        TextChoiceModel.objects.create(
            text_choice=TextChoiceModel.MyTextChoices.SECOND
        )
        obj = TextChoiceModel.objects.last()
        # The value should be a plain string
        self.assertIsInstance(obj.text_choice, str)
        self.assertEqual(obj.text_choice, 'second')
        self.assertEqual(str(obj.text_choice), 'second')

    def test_created_and_retrieved_have_same_type(self):
        """Test that created and retrieved objects have the same value type."""
        created_obj = TextChoiceModel.objects.create(
            text_choice=TextChoiceModel.MyTextChoices.THIRD
        )
        retrieved_obj = TextChoiceModel.objects.get(pk=created_obj.pk)

        # Both should have the same type and value
        self.assertEqual(type(created_obj.text_choice), type(retrieved_obj.text_choice))
        self.assertEqual(created_obj.text_choice, retrieved_obj.text_choice)
        self.assertEqual(str(created_obj.text_choice), str(retrieved_obj.text_choice))

    def test_setting_enum_converts_to_string(self):
        """Test that setting an enum value converts it to a string."""
        obj = TextChoiceModel()
        obj.text_choice = TextChoiceModel.MyTextChoices.FIRST

        # The value should be converted to a string immediately
        self.assertIsInstance(obj.text_choice, str)
        self.assertEqual(obj.text_choice, 'first')


class IntegerChoicesEnumValueTypeTests(TestCase):
    """Tests that IntegerChoices field values have consistent types."""

    def test_created_object_returns_int_value(self):
        """Test that a newly created object returns the integer value, not the enum."""
        obj = IntegerChoiceModel.objects.create(
            int_choice=IntegerChoiceModel.MyIntegerChoices.SMALL
        )
        # The value should be a plain integer, not an enum member
        self.assertIsInstance(obj.int_choice, int)
        self.assertEqual(obj.int_choice, 1)
        # Should not have enum string representation
        self.assertEqual(str(obj.int_choice), '1')

    def test_retrieved_object_returns_int_value(self):
        """Test that a retrieved object returns the integer value."""
        IntegerChoiceModel.objects.create(
            int_choice=IntegerChoiceModel.MyIntegerChoices.MEDIUM
        )
        obj = IntegerChoiceModel.objects.last()
        # The value should be a plain integer
        self.assertIsInstance(obj.int_choice, int)
        self.assertEqual(obj.int_choice, 2)
        self.assertEqual(str(obj.int_choice), '2')

    def test_created_and_retrieved_have_same_type(self):
        """Test that created and retrieved objects have the same value type."""
        created_obj = IntegerChoiceModel.objects.create(
            int_choice=IntegerChoiceModel.MyIntegerChoices.LARGE
        )
        retrieved_obj = IntegerChoiceModel.objects.get(pk=created_obj.pk)

        # Both should have the same type and value
        self.assertEqual(type(created_obj.int_choice), type(retrieved_obj.int_choice))
        self.assertEqual(created_obj.int_choice, retrieved_obj.int_choice)
        self.assertEqual(str(created_obj.int_choice), str(retrieved_obj.int_choice))

    def test_setting_enum_converts_to_int(self):
        """Test that setting an enum value converts it to an integer."""
        obj = IntegerChoiceModel()
        obj.int_choice = IntegerChoiceModel.MyIntegerChoices.SMALL

        # The value should be converted to an integer immediately
        self.assertIsInstance(obj.int_choice, int)
        self.assertEqual(obj.int_choice, 1)
