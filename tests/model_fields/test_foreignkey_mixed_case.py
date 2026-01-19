"""
Tests for ForeignKey with mixed-case app names.
Regression test for #31735.
"""
from django.db import models
from django.test import SimpleTestCase


class ForeignKeyMixedCaseAppTests(SimpleTestCase):
    """Test ForeignKey deconstruction with mixed-case app names."""

    def test_deconstruct_with_mixed_case_app_label(self):
        """
        ForeignKey.deconstruct() should preserve the app_label case when
        deconstructing a string model reference. This is important because
        app labels are case-sensitive in the app registry, while model names
        are case-insensitive.

        Regression test for #31735.
        """
        # Simulate a ForeignKey with a mixed-case app label
        field = models.ForeignKey('MixedCaseApp.MyModel', on_delete=models.CASCADE)
        field.model = type('TestModel', (), {'_meta': type('Meta', (), {
            'app_label': 'MixedCaseApp',
            'model_name': 'testmodel',
        })()})
        field.set_attributes_from_name('test_field')

        # When we have a string reference, the app_label case should be preserved
        # but model name should be lowercased
        name, path, args, kwargs = field.deconstruct()

        # The 'to' parameter should preserve app label case but lowercase model name
        # This matches what make_model_tuple expects and how apps are registered
        self.assertEqual(kwargs['to'], 'MixedCaseApp.mymodel')
