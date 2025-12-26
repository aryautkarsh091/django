"""
Test for JSONField readonly display issue in admin.
When JSONField values are displayed as readonly in the admin,
they should be shown as valid JSON, not Python dict representation.
"""
from django.contrib.admin.utils import display_for_field
from django.db import models
from django.test import SimpleTestCase


class JSONFieldDisplayTest(SimpleTestCase):
    """Test that JSONField values are displayed correctly in admin."""

    empty_value = '-empty-'

    def test_jsonfield_display_dict(self):
        """Test that JSONField dict values are displayed as valid JSON."""
        field = models.JSONField()
        value = {"foo": "bar"}
        result = display_for_field(value, field, self.empty_value)

        # Should be valid JSON: {"foo": "bar"}
        # NOT Python repr: {'foo': 'bar'}
        self.assertIn('"foo"', result, "Keys should be quoted with double quotes in JSON")
        self.assertIn('"bar"', result, "Values should be quoted with double quotes in JSON")
        self.assertNotIn("'foo'", result, "Should not contain single quotes like Python dict")

    def test_jsonfield_display_nested(self):
        """Test that nested JSONField values are displayed as valid JSON."""
        field = models.JSONField()
        value = {"nested": {"key": "value"}, "list": [1, 2, 3]}
        result = display_for_field(value, field, self.empty_value)

        self.assertIn('"nested"', result)
        self.assertIn('"key"', result)
        self.assertIn('"value"', result)
        # Should not contain Python-style single quotes
        self.assertNotIn("'nested'", result)

    def test_jsonfield_display_none(self):
        """Test that None values are displayed correctly."""
        field = models.JSONField()
        result = display_for_field(None, field, self.empty_value)
        self.assertEqual(result, self.empty_value)

    def test_jsonfield_display_list(self):
        """Test that JSONField list values are displayed as valid JSON."""
        field = models.JSONField()
        value = [1, 2, 3, "test"]
        result = display_for_field(value, field, self.empty_value)

        # Should be valid JSON array
        self.assertIn('"test"', result, "Strings in list should use double quotes")
        self.assertIn('[', result)
        self.assertIn(']', result)

    def test_jsonfield_display_string(self):
        """Test that JSONField string values are displayed as valid JSON."""
        field = models.JSONField()
        value = "just a string"
        result = display_for_field(value, field, self.empty_value)

        # Should be a JSON string
        self.assertIn('"just a string"', result)

    def test_jsonfield_display_number(self):
        """Test that JSONField number values are displayed correctly."""
        field = models.JSONField()

        # Integer
        result = display_for_field(42, field, self.empty_value)
        self.assertEqual(result, '42')

        # Float
        result = display_for_field(3.14, field, self.empty_value)
        self.assertEqual(result, '3.14')

    def test_jsonfield_display_boolean(self):
        """Test that JSONField boolean values are displayed correctly."""
        field = models.JSONField()

        # True should be lowercase 'true' in JSON
        result = display_for_field(True, field, self.empty_value)
        self.assertIn('true', result)

        # False should be lowercase 'false' in JSON
        result = display_for_field(False, field, self.empty_value)
        self.assertIn('false', result)

    def test_jsonfield_display_with_custom_encoder(self):
        """Test that JSONField with custom encoder still works."""
        import json
        from decimal import Decimal

        class CustomEncoder(json.JSONEncoder):
            def default(self, obj):
                if isinstance(obj, Decimal):
                    return str(obj)
                return super().default(obj)

        field = models.JSONField(encoder=CustomEncoder)
        value = {"price": Decimal("19.99")}
        result = display_for_field(value, field, self.empty_value)

        # Custom encoder should convert Decimal to string
        self.assertIn('"price"', result)
        self.assertIn('"19.99"', result)
