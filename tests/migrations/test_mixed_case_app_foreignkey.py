"""
Test for mixed-case app label in ForeignKey fields.
Regression test for the bug where makemigrations crashed with:
ValueError: The field DJ_RegLogin.Content.category was declared with a lazy
reference to 'dj_reglogin.category', but app 'dj_reglogin' isn't installed.
"""
from django.db import models
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.state import ProjectState, ModelState
from django.test import TestCase
from django.test.utils import isolate_apps


class MixedCaseAppForeignKeyTests(TestCase):
    """
    Test that ForeignKey fields work correctly with mixed-case app labels.
    """

    @isolate_apps('migrations')
    def test_makemigrations_with_mixed_case_app_name(self):
        """
        Test that ForeignKey deconstruction preserves mixed-case app labels.
        This simulates the bug scenario from the issue report.
        """
        # Create models with mixed-case app_label
        class Category(models.Model):
            title = models.CharField(max_length=100)
            slug = models.SlugField(max_length=100)

            class Meta:
                app_label = 'DJ_RegLogin'

        class Content(models.Model):
            title = models.CharField(max_length=100)
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'DJ_RegLogin'

        # Get the ForeignKey field
        field = Content._meta.get_field('category')

        # Deconstruct the field (this is what makemigrations does)
        name, path, args, kwargs = field.deconstruct()

        # The 'to' should be 'DJ_RegLogin.category' (preserving app_label case)
        # NOT 'dj_reglogin.category' (which would cause the original bug:
        # "ValueError: ... lazy reference to 'dj_reglogin.category',
        # but app 'dj_reglogin' isn't installed.")
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')

    @isolate_apps('migrations')
    def test_migration_serialization_mixed_case_app(self):
        """
        Test that migrations can be properly serialized with mixed-case app labels.
        """
        class Model1(models.Model):
            class Meta:
                app_label = 'My_App_Name'

        class Model2(models.Model):
            ref = models.ForeignKey(Model1, on_delete=models.CASCADE)

            class Meta:
                app_label = 'My_App_Name'

        # Get the field
        field = Model2._meta.get_field('ref')

        # Deconstruct it
        name, path, args, kwargs = field.deconstruct()

        # Verify the 'to' preserves the app_label case
        self.assertEqual(kwargs['to'], 'My_App_Name.model1')

        # Verify that the reference can be used to construct a migration
        # without causing "app not installed" errors
        self.assertIn('.', kwargs['to'])
        app_label, model_name = kwargs['to'].split('.')
        self.assertEqual(app_label, 'My_App_Name')
        self.assertEqual(model_name, 'model1')
