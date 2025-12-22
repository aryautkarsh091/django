"""
Test for ForeignKey with mixed-case app names in migrations.
Regression test for #31742.
"""
from django.db import models
from django.db.migrations.state import ModelState
from django.test import SimpleTestCase


class MixedCaseAppLabelTests(SimpleTestCase):
    """
    Test that ForeignKey deconstruct() properly handles app labels with
    mixed-case names during migrations.
    """

    def test_foreign_object_deconstruct_with_mixed_case_string_model(self):
        """
        Test ForeignObject.deconstruct() when remote_field.model is a string
        with a mixed-case app label.
        """
        # Create a ForeignKey with string model reference
        field = models.ForeignKey(
            'MixedCaseApp.RelatedModel',
            on_delete=models.CASCADE,
        )

        # Manually set the remote_field.model to a string to simulate
        # the state during migration creation when models aren't loaded yet
        field.remote_field.model = 'MixedCaseApp.RelatedModel'
        field.model = None  # Not attached to a model yet

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # The 'to' parameter should preserve the app_label case
        # It should be 'MixedCaseApp.relatedmodel' (preserving app label case, lowercasing model name)
        # NOT 'mixedcaseapp.relatedmodel' (both lowercased)
        self.assertEqual(kwargs['to'], 'MixedCaseApp.relatedmodel')

    def test_foreign_object_deconstruct_with_underscore_uppercase(self):
        """
        Test the exact scenario from the bug report: app name with
        underscores and uppercase letters in ForeignObject.deconstruct().
        """
        # Create a ForeignKey with string model reference
        field = models.ForeignKey(
            'DJ_RegLogin.Category',
            on_delete=models.CASCADE,
        )

        # Manually set the remote_field.model to a string
        field.remote_field.model = 'DJ_RegLogin.Category'
        field.model = None

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # The 'to' parameter should be 'DJ_RegLogin.category'
        # (preserving the app_label case, only model name lowercased)
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')

    def test_modelstate_with_foreign_key_to_mixed_case_app(self):
        """
        Test that ModelState correctly handles ForeignKey to a model
        in an app with a mixed-case label.
        """
        # Create a model state with a ForeignKey to a mixed-case app
        model_state = ModelState(
            'testapp',
            'MyModel',
            [
                ('id', models.AutoField(primary_key=True)),
                ('related', models.ForeignKey(
                    'MixedCaseApp.RelatedModel',
                    on_delete=models.CASCADE,
                )),
            ],
        )

        # Get the field from the model state
        fields_dict = dict(model_state.fields)
        related_field = fields_dict['related']

        # The field should have the remote_field.model as a string
        # with the original case preserved
        self.assertIsInstance(related_field.remote_field.model, str)

        # Deconstruct should preserve the app label case
        name, path, args, kwargs = related_field.deconstruct()
        # Should be 'MixedCaseApp.relatedmodel', not 'mixedcaseapp.relatedmodel'
        self.assertEqual(kwargs['to'], 'MixedCaseApp.relatedmodel')

    def test_foreign_object_deconstruct_without_app_label(self):
        """
        Test that ForeignObject.deconstruct() correctly handles model names
        without an app label (should just lowercase the model name).
        """
        field = models.ForeignKey(
            'RelatedModel',
            on_delete=models.CASCADE,
        )

        # Manually set the remote_field.model to a string without app label
        field.remote_field.model = 'RelatedModel'
        field.model = None

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # The 'to' parameter should be just the lowercased model name
        self.assertEqual(kwargs['to'], 'relatedmodel')
