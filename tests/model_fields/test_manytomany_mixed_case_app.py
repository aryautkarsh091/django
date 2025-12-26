"""
Tests for ManyToManyField with mixed-case app labels.
Check if ManyToManyField has the same issue as ForeignKey.
"""
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class ManyToManyMixedCaseAppTests(SimpleTestCase):
    """
    Test ManyToManyField deconstruction with mixed-case app labels.
    """

    @isolate_apps('model_fields')
    def test_manytomany_deconstruct_mixed_case_app_label(self):
        """
        ManyToManyField should properly deconstruct references with mixed-case app labels.
        """
        class Tag(models.Model):
            name = models.CharField(max_length=100)

            class Meta:
                app_label = 'MixedCase_App'

        class Article(models.Model):
            title = models.CharField(max_length=100)
            tags = models.ManyToManyField(Tag)

            class Meta:
                app_label = 'MixedCase_App'

        # Get the ManyToManyField
        field = Article._meta.get_field('tags')

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # Check the 'to' argument
        # For ManyToManyField with model classes, it uses app_label.object_name
        # which means it preserves the model name case (Tag, not tag)
        self.assertEqual(kwargs['to'], 'MixedCase_App.Tag')

    @isolate_apps('model_fields')
    def test_manytomany_deconstruct_string_reference(self):
        """
        Test ManyToManyField deconstruction when the relation is a string.
        """
        class Article(models.Model):
            tags = models.ManyToManyField('Tag')

            class Meta:
                app_label = 'TestApp_With_Case'

        # Get the field
        field = Article._meta.get_field('tags')

        # Simulate the case where remote_field.model is still a string
        original_model = field.remote_field.model
        field.remote_field.model = 'TestApp_With_Case.Tag'

        try:
            # Deconstruct the field
            name, path, args, kwargs = field.deconstruct()

            # For ManyToManyField, when the model is a string, it's used as-is
            self.assertEqual(kwargs['to'], 'TestApp_With_Case.Tag')
        finally:
            # Restore the original model
            field.remote_field.model = original_model
