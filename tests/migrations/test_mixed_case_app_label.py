"""
Tests for mixed-case app labels in migrations.

Regression test for the issue where ForeignKey fields with lazy references
to models in apps with mixed-case names (e.g., 'DJ_RegLogin') fail during
makemigrations/migrate with "app isn't installed" error.
"""

from django.apps.registry import Apps
from django.db import models
from django.db.migrations.state import ProjectState, ModelState
from django.test import SimpleTestCase


class MixedCaseAppLabelTests(SimpleTestCase):
    """
    Test that ForeignKey fields with string references work correctly
    when the app label contains mixed case (uppercase/lowercase letters).
    """

    def test_foreign_key_to_mixed_case_app(self):
        """
        Test that a ForeignKey reference to a model in an app with a mixed-case
        label (e.g., 'DJ_RegLogin') is resolved correctly.

        This reproduces the issue where:
        - App label in AppConfig: 'DJ_RegLogin'
        - String reference in ForeignKey: 'dj_reglogin.Category' (lowercase)
        - Error: "app 'dj_reglogin' isn't installed"
        """
        # Create a ProjectState with models in a mixed-case app label
        app_label = 'DJ_RegLogin'

        # Define Category model
        category_state = ModelState(
            app_label=app_label,
            name='Category',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('title', models.CharField(max_length=100)),
            ],
        )

        # Define Content model with ForeignKey to Category
        # The ForeignKey uses a lowercase string reference (common in user code)
        content_state = ModelState(
            app_label=app_label,
            name='Content',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('title', models.CharField(max_length=100)),
                ('category', models.ForeignKey('dj_reglogin.Category', on_delete=models.CASCADE)),
            ],
        )

        # Create project state with both models
        project_state = ProjectState(models={
            (app_label, 'category'): category_state,
            (app_label, 'content'): content_state,
        })

        # This should not raise ValueError about app not being installed
        apps = project_state.apps

        # Verify the models were registered correctly
        Category = apps.get_model(app_label, 'Category')
        Content = apps.get_model(app_label, 'Content')

        self.assertIsNotNone(Category)
        self.assertIsNotNone(Content)

        # Verify the ForeignKey was resolved correctly
        category_field = Content._meta.get_field('category')
        self.assertEqual(category_field.related_model, Category)

    def test_foreign_key_with_exact_case_match(self):
        """
        Test that ForeignKey references work when the case matches exactly.
        """
        app_label = 'DJ_RegLogin'

        category_state = ModelState(
            app_label=app_label,
            name='Category',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('title', models.CharField(max_length=100)),
            ],
        )

        # Use exact case match in string reference
        content_state = ModelState(
            app_label=app_label,
            name='Content',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('title', models.CharField(max_length=100)),
                ('category', models.ForeignKey('DJ_RegLogin.Category', on_delete=models.CASCADE)),
            ],
        )

        project_state = ProjectState(models={
            (app_label, 'category'): category_state,
            (app_label, 'content'): content_state,
        })

        apps = project_state.apps

        Category = apps.get_model(app_label, 'Category')
        Content = apps.get_model(app_label, 'Content')

        self.assertIsNotNone(Category)
        self.assertIsNotNone(Content)

        category_field = Content._meta.get_field('category')
        self.assertEqual(category_field.related_model, Category)

    def test_foreign_key_without_app_label(self):
        """
        Test that ForeignKey references without app label work in mixed-case apps.
        """
        app_label = 'DJ_RegLogin'

        category_state = ModelState(
            app_label=app_label,
            name='Category',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('title', models.CharField(max_length=100)),
            ],
        )

        # Use bare model name without app label
        content_state = ModelState(
            app_label=app_label,
            name='Content',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('title', models.CharField(max_length=100)),
                ('category', models.ForeignKey('Category', on_delete=models.CASCADE)),
            ],
        )

        project_state = ProjectState(models={
            (app_label, 'category'): category_state,
            (app_label, 'content'): content_state,
        })

        apps = project_state.apps

        Category = apps.get_model(app_label, 'Category')
        Content = apps.get_model(app_label, 'Content')

        self.assertIsNotNone(Category)
        self.assertIsNotNone(Content)

        category_field = Content._meta.get_field('category')
        self.assertEqual(category_field.related_model, Category)
