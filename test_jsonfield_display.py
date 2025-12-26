"""
Test to reproduce JSONField readonly display issue in admin.
When JSONField values are displayed as readonly in the admin,
they are shown as Python dict representation instead of valid JSON.
"""
from django.contrib.admin.utils import display_for_field
from django.db import models
from django.test import SimpleTestCase


class JSONFieldDisplayTest(SimpleTestCase):
    def test_jsonfield_display(self):
        """Test that JSONField values are displayed as valid JSON, not Python dict."""
        field = models.JSONField()

        # Test with a dict
        value = {"foo": "bar"}
        result = display_for_field(value, field, '-empty-')
        print(f"Dict result: {result}")
        # Should be valid JSON: {"foo": "bar"}
        # NOT Python repr: {'foo': 'bar'}
        self.assertIn('"foo"', result, "Keys should be quoted with double quotes in JSON")
        self.assertIn('"bar"', result, "Values should be quoted with double quotes in JSON")

        # Test with nested structure
        value = {"nested": {"key": "value"}, "list": [1, 2, 3]}
        result = display_for_field(value, field, '-empty-')
        print(f"Nested result: {result}")
        self.assertIn('"nested"', result)
        self.assertIn('"key"', result)
        self.assertIn('"value"', result)

        # Test with None
        result = display_for_field(None, field, '-empty-')
        print(f"None result: {result}")
        self.assertEqual(result, '-empty-')


if __name__ == '__main__':
    import django
    from django.conf import settings

    if not settings.configured:
        settings.configure(
            DEBUG=True,
            DATABASES={
                'default': {
                    'ENGINE': 'django.db.backends.sqlite3',
                    'NAME': ':memory:',
                }
            },
            INSTALLED_APPS=[
                'django.contrib.contenttypes',
                'django.contrib.auth',
            ],
        )
        django.setup()

    import unittest
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(JSONFieldDisplayTest)
    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
