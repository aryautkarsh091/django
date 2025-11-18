"""
Test for ForeignKey with mixed-case app names.
Regression test for the issue where makemigrations crashes when
an app name contains mixed case (e.g., 'DJ_RegLogin').
"""
from django.db import models
from django.db.migrations.state import ModelState, ProjectState
from django.test import SimpleTestCase


class MixedCaseAppNameTests(SimpleTestCase):
    """
    Tests to ensure ForeignKey fields work with mixed-case app names.
    """

    def test_foreignkey_deconstruct_with_mixed_case_app(self):
        """
        Test that ForeignKey.deconstruct() preserves app label case when the
        target model is a string reference.
        """
        # Create a model with a ForeignKey to another model in the same app
        field = models.ForeignKey("DJ_RegLogin.Category", on_delete=models.CASCADE)

        # Simulate the field being added to a model with mixed-case app label
        class FakeModel:
            class _meta:
                app_label = "DJ_RegLogin"
                model_name = "content"
                label_lower = "dj_reglogin.content"
                pk = None
                apps = None

        # Set the model on the field to simulate contribute_to_class
        field.model = FakeModel
        field.name = "category"

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # The 'to' argument should preserve the app label case (DJ_RegLogin)
        # but lowercase the model name (category)
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')

    def test_foreignkey_with_mixed_case_in_model_state(self):
        """
        Test that ModelState correctly handles ForeignKey fields
        with mixed-case app names in the 'to' parameter.
        """
        # This simulates what happens during makemigrations
        # when a model with a ForeignKey is processed
        category_state = ModelState(
            "DJ_RegLogin",
            "Category",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=100)),
            ]
        )

        content_state = ModelState(
            "DJ_RegLogin",
            "Content",
            [
                ("id", models.AutoField(primary_key=True)),
                ("title", models.CharField(max_length=100)),
                ("category", models.ForeignKey("DJ_RegLogin.Category", on_delete=models.CASCADE)),
            ]
        )

        # Create a project state with both models
        project_state = ProjectState()
        project_state.add_model(category_state)
        project_state.add_model(content_state)

        # Try to render the state - this should not raise an error
        apps = project_state.apps

        # Get the rendered Content model
        ContentModel = apps.get_model("DJ_RegLogin", "Content")

        # Verify the ForeignKey field exists and points to Category
        category_field = ContentModel._meta.get_field("category")
        self.assertIsInstance(category_field, models.ForeignKey)

        # The related model should be the Category model
        CategoryModel = apps.get_model("DJ_RegLogin", "Category")
        self.assertEqual(category_field.remote_field.model, CategoryModel)

    def test_resolve_relation_preserves_app_label_case(self):
        """
        Test that resolve_relation handles app labels correctly
        regardless of case.
        """
        from django.db.models.fields.related import resolve_relation

        # Create a fake model with mixed-case app label
        class FakeModel:
            class _meta:
                app_label = "DJ_RegLogin"
                model_name = "content"

        # Test with bare model name (should prepend app_label)
        result = resolve_relation(FakeModel, "Category")
        self.assertEqual(result, "DJ_RegLogin.Category")

        # Test with full reference (should return as-is)
        result = resolve_relation(FakeModel, "DJ_RegLogin.Category")
        self.assertEqual(result, "DJ_RegLogin.Category")

        # Test with lowercase reference
        result = resolve_relation(FakeModel, "dj_reglogin.category")
        self.assertEqual(result, "dj_reglogin.category")
