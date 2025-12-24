"""
Test for mixed-case app names in ForeignKey deconstruction.
Regression test for issue where makemigrations crashes for ForeignKey
with mixed-case app names.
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
            ("DJ_RegLogin.Category", "DJ_RegLogin.category"),
            ("Snake_Case_App.MyModel", "Snake_Case_App.mymodel"),
        ]

        for input_ref, expected_output in test_cases:
            with self.subTest(input=input_ref):
                field = models.ForeignKey(input_ref, models.CASCADE)
                _, _, _, kwargs = field.deconstruct()
                self.assertEqual(kwargs["to"], expected_output)

    def test_foreign_key_without_app_label(self):
        """Test that model name without app label is lowercased."""
        field = models.ForeignKey("Category", models.CASCADE)
        _, _, _, kwargs = field.deconstruct()
        self.assertEqual(kwargs["to"], "category")

    def test_one_to_one_mixed_case_app_label(self):
        """Test that OneToOneField also preserves app_label case."""
        field = models.OneToOneField("DJ_RegLogin.Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(path, "django.db.models.OneToOneField")
        self.assertEqual(kwargs["to"], "DJ_RegLogin.category")

    def test_many_to_many_mixed_case_app_label(self):
        """
        Test that ManyToManyField preserves the entire string as-is.

        Note: ManyToManyField doesn't lowercase the model name when the
        remote_field.model is a string. This is different from ForeignKey
        which needs to normalize to match make_model_tuple behavior.
        """
        field = models.ManyToManyField("DJ_RegLogin.Category")
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(path, "django.db.models.ManyToManyField")
        # ManyToManyField preserves the entire string as-is when it's a string
        self.assertEqual(kwargs["to"], "DJ_RegLogin.Category")

    def test_foreign_key_with_multiple_dots(self):
        """Test that only the first dot is used to split app_label and model."""
        # Edge case: model name with dots (shouldn't happen in practice, but test the split logic)
        field = models.ForeignKey("MyApp.Model.Extra", models.CASCADE)
        _, _, _, kwargs = field.deconstruct()
        # Should split on first dot only: app_label="MyApp", model_name="Model.Extra"
        self.assertEqual(kwargs["to"], "MyApp.model.extra")

    def test_uppercase_app_with_uppercase_model(self):
        """Test all uppercase combinations."""
        field = models.ForeignKey("UPPERCASE.MODEL", models.CASCADE)
        _, _, _, kwargs = field.deconstruct()
        self.assertEqual(kwargs["to"], "UPPERCASE.model")

    def test_underscore_app_label(self):
        """Test app labels with underscores."""
        test_cases = [
            ("my_app_name.Model", "my_app_name.model"),
            ("MY_APP_NAME.Model", "MY_APP_NAME.model"),
            ("My_App_Name.Model", "My_App_Name.model"),
        ]

        for input_ref, expected_output in test_cases:
            with self.subTest(input=input_ref):
                field = models.ForeignKey(input_ref, models.CASCADE)
                _, _, _, kwargs = field.deconstruct()
                self.assertEqual(kwargs["to"], expected_output)
