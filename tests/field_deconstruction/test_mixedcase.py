"""
Test for mixed-case app names in ForeignKey deconstruction.
Regression test for #issue mentioned in the fix.
"""
from django.db import models
from django.test import SimpleTestCase


class MixedCaseAppNameTests(SimpleTestCase):
    """Test that ForeignKey deconstruction preserves app_label case."""

    def test_foreign_key_mixed_case_app_label(self):
        """
        Test that ForeignKey with a mixed-case app name (e.g., DJ_RegLogin)
        correctly deconstructs with the app_label case preserved.

        Regression test for issue where "DJ_RegLogin.Category" was being
        lowercased to "dj_reglogin.category", causing app lookup failures.
        """
        # Test with mixed-case app label
        field = models.ForeignKey("DJ_RegLogin.Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(path, "django.db.models.ForeignKey")
        self.assertEqual(args, [])
        # App label should preserve case, model name should be lowercase
        self.assertEqual(kwargs["to"], "DJ_RegLogin.category")
        self.assertEqual(kwargs["on_delete"], models.CASCADE)

    def test_foreign_key_preserves_app_label_case(self):
        """Test various app_label case combinations."""
        test_cases = [
            ("MyApp.Model", "MyApp.model"),
            ("my_app.Model", "my_app.model"),
            ("MY_APP.Model", "MY_APP.model"),
            ("CamelCaseApp.SomeModel", "CamelCaseApp.somemodel"),
        ]

        for input_ref, expected_output in test_cases:
            with self.subTest(input=input_ref):
                field = models.ForeignKey(input_ref, models.CASCADE)
                _, _, _, kwargs = field.deconstruct()
                self.assertEqual(kwargs["to"], expected_output)

    def test_one_to_one_mixed_case_app_label(self):
        """Test that OneToOneField also preserves app_label case."""
        field = models.OneToOneField("DJ_RegLogin.Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(path, "django.db.models.OneToOneField")
        self.assertEqual(kwargs["to"], "DJ_RegLogin.category")
