"""
Tests for ForeignKey with mixed-case app labels.
Regression test for issue where makemigrations crashes for ForeignKey
with mixed-case app name.
"""
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class ForeignKeyMixedCaseAppTests(SimpleTestCase):
    """
    Test ForeignKey deconstruction with mixed-case app labels.
    """

    @isolate_apps('model_fields')
    def test_foreign_key_deconstruct_mixed_case_app_label(self):
        """
        ForeignKey should properly deconstruct string references with mixed-case
        app labels, preserving the app_label case while lowercasing model_name.
        """
        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'MixedCase_App'

        class Content(models.Model):
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'MixedCase_App'

        # Get the ForeignKey field
        field = Content._meta.get_field('category')

        # Deconstruct the field (this is what makemigrations does)
        name, path, args, kwargs = field.deconstruct()

        # The 'to' argument should preserve app_label case but lowercase model name
        # It should be 'MixedCase_App.category', not 'mixedcase_app.category'
        self.assertEqual(kwargs['to'], 'MixedCase_App.category')

    @isolate_apps('model_fields')
    def test_foreign_key_deconstruct_uppercase_app_label(self):
        """
        Test the specific case from the bug report with DJ_RegLogin.
        """
        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'DJ_RegLogin'

        class Content(models.Model):
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'DJ_RegLogin'

        # Get the ForeignKey field
        field = Content._meta.get_field('category')

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # Should be 'DJ_RegLogin.category', not 'dj_reglogin.category'
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')

    @isolate_apps('model_fields')
    def test_foreign_key_deconstruct_string_reference(self):
        """
        Test ForeignKey deconstruction when the relation is a string (lazy reference).
        This test simulates the situation where the model reference is still a string
        at deconstruction time (e.g., during makemigrations).
        """
        class Content(models.Model):
            # Use a string reference to a model in the same app
            category = models.ForeignKey('Category', on_delete=models.CASCADE)

            class Meta:
                app_label = 'TestApp_With_Case'

        # Get the field
        field = Content._meta.get_field('category')

        # Simulate the case where remote_field.model is still a string
        # (this happens during migrations before models are fully loaded)
        # Temporarily replace the remote_field.model with a string
        original_model = field.remote_field.model
        field.remote_field.model = 'TestApp_With_Case.Category'

        try:
            # Deconstruct the field
            name, path, args, kwargs = field.deconstruct()

            # The 'to' should preserve app_label case: 'TestApp_With_Case.category'
            # NOT 'testapp_with_case.category'
            self.assertEqual(kwargs['to'], 'TestApp_With_Case.category')
        finally:
            # Restore the original model
            field.remote_field.model = original_model

    @isolate_apps('model_fields')
    def test_foreign_key_deconstruct_with_underscores(self):
        """
        Test ForeignKey with app label that has both mixed case and underscores.
        """
        class Model1(models.Model):
            class Meta:
                app_label = 'My_Mixed_Case_App'

        class Model2(models.Model):
            ref = models.ForeignKey(Model1, on_delete=models.CASCADE)

            class Meta:
                app_label = 'My_Mixed_Case_App'

        field = Model2._meta.get_field('ref')
        name, path, args, kwargs = field.deconstruct()

        # Should preserve the exact app_label case
        self.assertEqual(kwargs['to'], 'My_Mixed_Case_App.model1')
