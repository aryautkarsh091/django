"""
Tests for proper handling of TextChoices and IntegerChoices field values.

Tests that enum values are correctly converted to their underlying values
when used with model fields.
"""
from django.db import models
from django.test import SimpleTestCase
from django.utils.translation import gettext_lazy as _


class TextChoiceEnum(models.TextChoices):
    FIRST = "first", _("First Choice")
    SECOND = "second", _("Second Choice")


class IntChoiceEnum(models.IntegerChoices):
    ONE = 1, _("First Option")
    TWO = 2, _("Second Option")


class FieldEnumConversionTests(SimpleTestCase):
    """Test that fields properly convert enum values to their underlying values."""

    def test_charfield_converts_textchoices_to_python(self):
        """CharField.to_python() should extract the value from TextChoices enums."""
        field = models.CharField(max_length=10, choices=TextChoiceEnum.choices)

        # Test with enum value
        result = field.to_python(TextChoiceEnum.FIRST)
        self.assertIsInstance(result, str)
        self.assertEqual(result, "first")
        # The result should be a plain str, not an enum member
        self.assertNotIsInstance(result, models.TextChoices)
        # str() should return the value, not the enum name
        self.assertEqual(str(result), "first")

        # Test with plain string (should still work)
        result = field.to_python("first")
        self.assertIsInstance(result, str)
        self.assertEqual(result, "first")

        # Test with None
        result = field.to_python(None)
        self.assertIsNone(result)

    def test_charfield_converts_textchoices_get_prep_value(self):
        """CharField.get_prep_value() should extract the value from TextChoices enums."""
        field = models.CharField(max_length=10, choices=TextChoiceEnum.choices)

        # Test with enum value
        result = field.get_prep_value(TextChoiceEnum.SECOND)
        self.assertEqual(result, "second")
        self.assertIsInstance(result, str)

    def test_integerfield_converts_integerchoices_to_python(self):
        """IntegerField.to_python() should extract the value from IntegerChoices enums."""
        field = models.IntegerField(choices=IntChoiceEnum.choices)

        # Test with enum value
        result = field.to_python(IntChoiceEnum.ONE)
        self.assertIsInstance(result, int)
        self.assertEqual(result, 1)

        # Test with plain int (should still work)
        result = field.to_python(1)
        self.assertIsInstance(result, int)
        self.assertEqual(result, 1)

        # Test with None
        result = field.to_python(None)
        self.assertIsNone(result)

    def test_integerfield_converts_integerchoices_get_prep_value(self):
        """IntegerField.get_prep_value() should extract the value from IntegerChoices enums."""
        field = models.IntegerField(choices=IntChoiceEnum.choices)

        # Test with enum value
        result = field.get_prep_value(IntChoiceEnum.TWO)
        self.assertEqual(result, 2)
        self.assertIsInstance(result, int)

    def test_textfield_converts_textchoices_to_python(self):
        """TextField.to_python() should extract the value from TextChoices enums."""
        field = models.TextField(choices=TextChoiceEnum.choices)

        # Test with enum value
        result = field.to_python(TextChoiceEnum.FIRST)
        self.assertIsInstance(result, str)
        self.assertEqual(result, "first")

        # Test with plain string (should still work)
        result = field.to_python("first")
        self.assertIsInstance(result, str)
        self.assertEqual(result, "first")

    def test_textfield_converts_textchoices_get_prep_value(self):
        """TextField.get_prep_value() should extract the value from TextChoices enums."""
        field = models.TextField(choices=TextChoiceEnum.choices)

        # Test with enum value
        result = field.get_prep_value(TextChoiceEnum.SECOND)
        self.assertEqual(result, "second")
        self.assertIsInstance(result, str)

    def test_field_base_class_converts_enum_get_prep_value(self):
        """Field.get_prep_value() should extract the value from any enum."""
        field = models.Field()

        # Test with TextChoices enum
        result = field.get_prep_value(TextChoiceEnum.FIRST)
        self.assertEqual(result, "first")

        # Test with IntegerChoices enum
        result = field.get_prep_value(IntChoiceEnum.ONE)
        self.assertEqual(result, 1)
