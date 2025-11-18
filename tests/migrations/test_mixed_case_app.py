"""
Test for ForeignKey with mixed-case app names.
"""
from django.db import models
from django.db.migrations.state import ModelState, ProjectState
from django.test import TestCase


class MixedCaseAppNameTests(TestCase):
    """Test ForeignKey deconstruction with mixed-case app names."""

    def test_foreign_key_deconstruct_with_mixed_case_app_label(self):
        """
        ForeignKey.deconstruct() should preserve the case of app labels
        when the model is provided as a string reference.
        """
        # Create a simple field with a string reference to a model in a mixed-case app
        field = models.ForeignKey('MixedCaseApp.Category', on_delete=models.CASCADE)
        field.set_attributes_from_name('category')

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # The 'to' parameter should preserve the mixed-case app label
        # but lowercase the model name
        self.assertEqual(kwargs['to'], 'MixedCaseApp.category')

    def test_foreign_key_deconstruct_with_mixed_case_app_label_label_lower(self):
        """
        Test that ForeignKey correctly uses label_lower for model classes.
        label_lower preserves app_label case but uses lowercase model_name.
        """
        # Create a model state with mixed case app label
        author_state = ModelState(
            "MixedCaseApp",
            "Author",
            [
                ("id", models.AutoField(primary_key=True)),
                ("name", models.CharField(max_length=200)),
            ],
        )

        book_state = ModelState(
            "MixedCaseApp",
            "Book",
            [
                ("id", models.AutoField(primary_key=True)),
                ("author", models.ForeignKey("MixedCaseApp.Author", on_delete=models.CASCADE)),
            ],
        )

        # Create a project state with these models
        project_state = ProjectState()
        project_state.add_model(author_state)
        project_state.add_model(book_state)

        # Render the state to get actual model classes
        apps = project_state.apps
        Book = apps.get_model("MixedCaseApp", "Book")

        # Get the ForeignKey field
        author_field = Book._meta.get_field("author")

        # Deconstruct the field
        name, path, args, kwargs = author_field.deconstruct()

        # The 'to' should use label_lower format which preserves app_label case
        # but lowercases the model name
        self.assertEqual(kwargs['to'], 'MixedCaseApp.author')
