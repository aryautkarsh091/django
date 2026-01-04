"""
Tests for ForeignKey with mixed-case app names.
Regression test for #31618.
"""
from django.db import models
from django.test import TestCase


class MixedCaseAppForeignKeyTests(TestCase):
    """
    Test that ForeignKey deconstruction preserves app label case.
    """

    def test_foreignkey_deconstruct_with_mixed_case_app_label(self):
        """
        Test that ForeignKey.deconstruct() preserves the case of the app label
        when the related model is a string reference.

        Regression test for #31618 where ForeignKey with lazy string references
        to models in mixed-case app labels would fail during makemigrations because
        the app label case was not preserved.
        """
        # Create models with a mixed-case app label
        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'DJ_RegLogin'

        class Content(models.Model):
            title = models.CharField(max_length=100)
            # String reference to model in same app - this gets resolved to
            # "DJ_RegLogin.Category" by resolve_relation()
            category = models.ForeignKey('Category', on_delete=models.CASCADE)

            class Meta:
                app_label = 'DJ_RegLogin'

        # Trigger the lazy operation to resolve the string reference
        # This happens during model setup
        Content._meta.apps.clear_cache()

        # Get the field and deconstruct it
        field = Content._meta.get_field('category')

        # Before the fix, if remote_field.model is still a string (lazy reference),
        # deconstruct() would call .lower() on it, converting "DJ_RegLogin.Category"
        # to "dj_reglogin.category", causing the app to not be found.

        # After resolving, remote_field.model should be the actual model class
        # so we need to test the case where it's still a string

        # Let's manually test what would happen with a string reference
        from django.db.models.fields.related import ForeignKey

        # Create a field with a string reference that hasn't been resolved yet
        test_field = ForeignKey('DJ_RegLogin.Category', on_delete=models.CASCADE)
        test_field.name = 'test_category'
        test_field.model = Content

        # Mock the remote_field.model to be a string (as it would be before resolution)
        test_field.remote_field.model = 'DJ_RegLogin.Category'

        # Now deconstruct - this should preserve the case
        name, path, args, kwargs = test_field.deconstruct()

        # The 'to' should preserve the original case of the app label
        to_value = kwargs['to']
        app_label, model_name = to_value.split('.')

        # App label should preserve original case (not 'dj_reglogin')
        self.assertEqual(app_label, 'DJ_RegLogin')

    def test_manytomany_deconstruct_with_mixed_case_app_label(self):
        """
        Test that ManyToManyField.deconstruct() preserves the case of the app label
        when the related model is a string reference.

        Regression test for #31618 where ManyToManyField with lazy string references
        to models in mixed-case app labels would fail during makemigrations because
        the app label case was not preserved.
        """
        # Create models with a mixed-case app label
        class Tag(models.Model):
            name = models.CharField(max_length=100)

            class Meta:
                app_label = 'DJ_RegLogin'

        class Article(models.Model):
            title = models.CharField(max_length=100)
            tags = models.ManyToManyField('DJ_RegLogin.Tag')

            class Meta:
                app_label = 'DJ_RegLogin'

        # Create a field with a string reference that hasn't been resolved yet
        from django.db.models.fields.related import ManyToManyField

        test_field = ManyToManyField('DJ_RegLogin.Tag')
        test_field.name = 'test_tags'
        test_field.model = Article

        # Mock the remote_field.model to be a string (as it would be before resolution)
        test_field.remote_field.model = 'DJ_RegLogin.Tag'

        # Now deconstruct - this should preserve the case
        name, path, args, kwargs = test_field.deconstruct()

        # The 'to' should preserve the original case of the app label
        to_value = kwargs['to']
        app_label, model_name = to_value.split('.')

        # App label should preserve original case (not 'dj_reglogin')
        self.assertEqual(app_label, 'DJ_RegLogin')
