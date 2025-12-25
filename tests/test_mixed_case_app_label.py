"""
Regression test for issue where makemigrations crashes for ForeignKey with mixed-case app name.

When an app name has mixed case (e.g., 'DJ_RegLogin'), the label_lower property should
return a fully lowercased string (e.g., 'dj_reglogin.category'), not just lowercase the
model name.
"""
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class MixedCaseAppLabelTest(SimpleTestCase):
    """Test that mixed-case app labels work correctly with ForeignKey fields."""

    @isolate_apps('test_mixed_case_app_label')
    def test_label_lower_with_mixed_case_app(self):
        """Test that label_lower properly lowercases the app label."""

        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'MixedCaseApp'

        # The label should preserve the original case
        self.assertEqual(Category._meta.label, 'MixedCaseApp.Category')

        # The label_lower should lowercase BOTH app_label and model_name
        self.assertEqual(Category._meta.label_lower, 'mixedcaseapp.category')

    @isolate_apps('test_mixed_case_app_label')
    def test_foreignkey_deconstruct_with_mixed_case_app(self):
        """Test that ForeignKey.deconstruct() works with mixed-case app labels."""

        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'MixedCaseApp'

        class Content(models.Model):
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'MixedCaseApp'

        # Deconstruct the ForeignKey field
        field = Content._meta.get_field('category')
        name, path, args, kwargs = field.deconstruct()

        # The 'to' argument should be lowercased consistently
        self.assertEqual(kwargs['to'], 'mixedcaseapp.category')

    @isolate_apps('test_mixed_case_app_label')
    def test_bare_model_reference_with_mixed_case_app(self):
        """Test that bare model references (e.g., 'Category') work with mixed-case apps."""

        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'DJ_RegLogin'

        class Content(models.Model):
            # Using bare model name (without app label)
            category = models.ForeignKey('Category', on_delete=models.CASCADE)

            class Meta:
                app_label = 'DJ_RegLogin'

        # The field should resolve properly
        field = Content._meta.get_field('category')
        name, path, args, kwargs = field.deconstruct()

        # The 'to' argument should be fully lowercased
        # This tests the fix for the issue where it was creating 'DJ_RegLogin.category'
        # instead of 'dj_reglogin.category'
        self.assertEqual(kwargs['to'], 'dj_reglogin.category')
