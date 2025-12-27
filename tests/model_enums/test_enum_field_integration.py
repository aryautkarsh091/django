"""
Integration tests for TextChoices/IntegerChoices with model fields.

Tests that demonstrate the fix for the issue where enum values were not
properly converted to their underlying values, causing inconsistent behavior
between created and retrieved objects.
"""
from django.db import models
from django.test import SimpleTestCase
from django.utils.translation import gettext_lazy as _


class MyTextChoice(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice, it is")
    SECOND_CHOICE = "second", _("The second choice, it is")


class MyIntChoice(models.IntegerChoices):
    ONE = 1, _("First option")
    TWO = 2, _("Second option")


class EnumFieldIntegrationTests(SimpleTestCase):
    """
    Test that enum values are properly converted to their underlying values.

    This test suite verifies the fix for the issue where TextChoices/IntegerChoices
    values were not being converted correctly, causing str(enum_value) to return
    'MyEnum.VALUE' instead of the actual value.
    """

    def test_textchoices_charfield_simulates_create_scenario(self):
        """
        Test that simulates the object creation scenario from the bug report.

        The original issue: when creating an object with MyChoice.FIRST_CHOICE,
        str(my_object.my_str_value) would return "MyChoice.FIRST_CHOICE"
        instead of "first".
        """
        field = models.CharField(max_length=10, choices=MyTextChoice.choices)

        # Simulate what happens when you create an object with an enum value
        # The field's to_python() method should convert it to the underlying value
        enum_value = MyTextChoice.FIRST_CHOICE
        converted_value = field.to_python(enum_value)

        # After conversion, should be a plain str
        self.assertIsInstance(converted_value, str)
        self.assertEqual(converted_value, "first")

        # Most importantly: str() should return "first", not "MyTextChoice.FIRST_CHOICE"
        self.assertEqual(str(converted_value), "first")
        self.assertNotEqual(str(converted_value), "MyTextChoice.FIRST_CHOICE")

        # The converted value should not be an enum instance
        self.assertNotIsInstance(converted_value, models.TextChoices)

    def test_textchoices_charfield_simulates_retrieve_scenario(self):
        """
        Test that simulates the object retrieval scenario.

        When retrieving from database, the value comes back as a plain string,
        which should match what we get from the creation scenario.
        """
        field = models.CharField(max_length=10, choices=MyTextChoice.choices)

        # Simulate retrieving from database (comes back as plain string)
        db_value = "first"
        converted_value = field.to_python(db_value)

        # Should still be a plain str
        self.assertIsInstance(converted_value, str)
        self.assertEqual(converted_value, "first")
        self.assertEqual(str(converted_value), "first")

    def test_integerchoices_integerfield_conversion(self):
        """Test that IntegerField properly converts IntegerChoices enums."""
        field = models.IntegerField(choices=MyIntChoice.choices)

        # Simulate creating with enum value
        enum_value = MyIntChoice.ONE
        converted_value = field.to_python(enum_value)

        # Should be a plain int
        self.assertIsInstance(converted_value, int)
        self.assertEqual(converted_value, 1)
        self.assertEqual(str(converted_value), "1")

        # The converted value should not be an enum instance
        self.assertNotIsInstance(converted_value, models.IntegerChoices)

    def test_enum_value_equality_after_conversion(self):
        """
        Test that enum values are equal to their underlying values after conversion.

        This ensures that comparisons work correctly for API communication, etc.
        """
        text_field = models.CharField(max_length=10, choices=MyTextChoice.choices)
        int_field = models.IntegerField(choices=MyIntChoice.choices)

        # Convert enum values
        text_result = text_field.to_python(MyTextChoice.FIRST_CHOICE)
        int_result = int_field.to_python(MyIntChoice.ONE)

        # Should be equal to the underlying values
        self.assertEqual(text_result, "first")
        self.assertEqual(int_result, 1)

        # Should work in string/int context without surprises
        self.assertEqual(f"Value is: {text_result}", "Value is: first")
        self.assertEqual(int_result + 1, 2)
