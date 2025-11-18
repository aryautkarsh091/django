"""
Regression test for issue with makemigrations crashing for ForeignKey with mixed-case app name.

This test simulates the actual bug report scenario where a user has an app
named 'DJ_RegLogin' (with mixed case) and defines ForeignKey relationships
between models in that app.
"""
from django.db import models
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.questioner import NonInteractiveMigrationQuestioner
from django.db.migrations.state import ModelState, ProjectState
from django.test import TestCase


class MixedCaseAppRegressionTest(TestCase):
    """
    Regression test for ForeignKey with mixed-case app names.

    The bug occurred when running makemigrations on a project with an app
    that has a mixed-case name (e.g., 'DJ_RegLogin'). The ForeignKey field's
    deconstruct method would lowercase the entire app_label.model_name reference,
    causing the app registry lookup to fail since the app was registered with
    the original mixed-case name.
    """

    def test_makemigrations_with_mixed_case_app_and_foreignkey(self):
        """
        Test that makemigrations works correctly with mixed-case app names
        and ForeignKey fields.

        This simulates the scenario from the bug report where:
        1. An app is named 'DJ_RegLogin'
        2. It contains a Category model
        3. It contains a Content model with a ForeignKey to Category
        """
        # Simulate the initial empty state
        before_state = ProjectState()

        # Simulate adding models to the mixed-case app
        after_state = ProjectState()

        # Add Category model
        category_state = ModelState(
            "DJ_RegLogin",
            "Category",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=100, db_index=True)),
                ("slug", models.SlugField(max_length=100, db_index=True)),
            ]
        )
        after_state.add_model(category_state)

        # Add Content model with ForeignKey to Category
        content_state = ModelState(
            "DJ_RegLogin",
            "Content",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=100, unique=True)),
                ("slug", models.SlugField(max_length=100, unique=True)),
                ("category", models.ForeignKey("DJ_RegLogin.Category", on_delete=models.CASCADE)),
            ]
        )
        after_state.add_model(content_state)

        # Run the autodetector to generate migrations
        questioner = NonInteractiveMigrationQuestioner(specified_apps={'DJ_RegLogin'}, dry_run=True)
        autodetector = MigrationAutodetector(
            before_state,
            after_state,
            questioner,
        )

        # This should not raise a ValueError about app not being installed
        changes = autodetector._detect_changes()

        # Verify that migrations were generated
        self.assertIn('DJ_RegLogin', changes)

        # Verify that the changes contain CreateModel operations
        self.assertEqual(len(changes['DJ_RegLogin']), 1)
        migration = changes['DJ_RegLogin'][0]
        self.assertEqual(len(migration.operations), 2)

        # Check that both models were created
        model_names = {op.name for op in migration.operations}
        self.assertEqual(model_names, {'Category', 'Content'})

        # Verify the ForeignKey field was correctly handled
        content_op = [op for op in migration.operations if op.name == 'Content'][0]
        category_field = dict(content_op.fields)['category']

        # The deconstruct should preserve the app label case
        name, path, args, kwargs = category_field.deconstruct()
        # The 'to' should be 'DJ_RegLogin.category' (preserving app label case, lowercasing model name)
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')

    def test_foreignkey_to_string_reference_with_mixed_case(self):
        """
        Test that ForeignKey string references with mixed-case app names
        work correctly when the model state is rendered.
        """
        # Create project state with mixed-case app
        project_state = ProjectState()

        # Add two models with a ForeignKey relationship
        author_state = ModelState(
            "MyMixedCaseApp",
            "Author",
            [
                ("id", models.AutoField(primary_key=True)),
                ("name", models.CharField(max_length=100)),
            ]
        )
        project_state.add_model(author_state)

        book_state = ModelState(
            "MyMixedCaseApp",
            "Book",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=200)),
                ("author", models.ForeignKey("MyMixedCaseApp.Author", on_delete=models.CASCADE)),
            ]
        )
        project_state.add_model(book_state)

        # Render the state - this should not raise an error about the app not being installed
        apps = project_state.apps

        # Verify the models are accessible
        Author = apps.get_model("MyMixedCaseApp", "Author")
        Book = apps.get_model("MyMixedCaseApp", "Book")

        # Verify the ForeignKey relationship is correctly set up
        author_field = Book._meta.get_field("author")
        self.assertIsInstance(author_field, models.ForeignKey)
        self.assertEqual(author_field.remote_field.model, Author)
