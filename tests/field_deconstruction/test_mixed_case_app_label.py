"""
Test for mixed-case app label support in ForeignKey/OneToOneField deconstruct.
Regression test for ticket #XXXXX.
"""
from django.db import models
from django.test import SimpleTestCase


class MixedCaseAppLabelTests(SimpleTestCase):
    """
    Test that ForeignKey and OneToOneField preserve mixed-case app labels
    during deconstruction to support apps with names like 'DJ_RegLogin'.
    """

    def test_foreign_key_string_with_mixed_case_app_label(self):
        """
        When a ForeignKey is defined with a string reference that includes
        a mixed-case app label, the deconstruct() method should preserve
        the app label case and only lowercase the model name.
        """
        # Case from the bug report
        field = models.ForeignKey("DJ_RegLogin.Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "DJ_RegLogin.category")

        # Other mixed-case examples
        field = models.ForeignKey("MyApp_FooBar.SomeModel", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "MyApp_FooBar.somemodel")

        field = models.ForeignKey("UPPERCASE_APP.TestModel", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "UPPERCASE_APP.testmodel")

    def test_foreign_key_string_without_app_label(self):
        """
        When a ForeignKey is defined with just a model name (no app label),
        it should be lowercased as before.
        """
        field = models.ForeignKey("Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "category")

        field = models.ForeignKey("MyModel", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "mymodel")

    def test_one_to_one_field_string_with_mixed_case_app_label(self):
        """
        When a OneToOneField is defined with a string reference that includes
        a mixed-case app label, the deconstruct() method should preserve
        the app label case and only lowercase the model name.
        """
        field = models.OneToOneField("DJ_RegLogin.Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "DJ_RegLogin.category")

        field = models.OneToOneField("MyApp_FooBar.SomeModel", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "MyApp_FooBar.somemodel")

    def test_one_to_one_field_string_without_app_label(self):
        """
        When a OneToOneField is defined with just a model name (no app label),
        it should be lowercased as before.
        """
        field = models.OneToOneField("Category", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        self.assertEqual(kwargs['to'], "category")

    def test_foreign_key_multiple_dots_in_string(self):
        """
        Edge case: If the string has multiple dots (though invalid), only split
        on the first dot to preserve the rest as the model name.
        """
        field = models.ForeignKey("MyApp.Some.Model", models.CASCADE)
        name, path, args, kwargs = field.deconstruct()
        # Split on first dot only
        self.assertEqual(kwargs['to'], "MyApp.some.model")
