"""
Test to reproduce the exact issue from the bug report:
makemigrations crashes for ForeignKey with mixed-case app name.
"""
from django.db import models
from django.db.migrations.state import ModelState, ProjectState
from django.test import TestCase


class MixedCaseAppIssueReproduction(TestCase):
    """
    Reproduce the issue: "The field DJ_RegLogin.Content.category was declared
    with a lazy reference to 'dj_reglogin.category', but app 'dj_reglogin'
    isn't installed."
    """

    def test_foreign_key_with_mixed_case_app_does_not_crash(self):
        """
        Test the exact scenario from the bug report where an app with
        mixed-case name (DJ_RegLogin) has models with ForeignKey relationships.

        The bug was that ForeignKey.deconstruct() would lowercase the entire
        string "DJ_RegLogin.Category" to "dj_reglogin.category", but the app
        registry uses "DJ_RegLogin" (preserving case), causing a lookup failure.
        """
        # Create Category model state
        category_state = ModelState(
            "DJ_RegLogin",
            "Category",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=100)),
                ("slug", models.SlugField(max_length=100)),
            ],
        )

        # Create Content model state with ForeignKey to Category
        content_state = ModelState(
            "DJ_RegLogin",
            "Content",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=100)),
                ("category", models.ForeignKey("DJ_RegLogin.Category", on_delete=models.CASCADE)),
            ],
        )

        # Create a project state with these models
        project_state = ProjectState()
        project_state.add_model(category_state)
        project_state.add_model(content_state)

        # This should not raise ValueError about app not being installed
        # Before the fix, this would fail with:
        # ValueError: The field DJ_RegLogin.Content.category was declared with
        # a lazy reference to 'dj_reglogin.category', but app 'dj_reglogin'
        # isn't installed.
        apps = project_state.apps

        # Verify we can get the models
        Category = apps.get_model("DJ_RegLogin", "Category")
        Content = apps.get_model("DJ_RegLogin", "Content")

        # Verify the ForeignKey field exists and points to the right model
        category_field = Content._meta.get_field("category")
        self.assertEqual(category_field.remote_field.model, Category)

        # Verify deconstruct returns the correct format
        name, path, args, kwargs = category_field.deconstruct()
        # Should preserve app_label case but lowercase model name
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')
