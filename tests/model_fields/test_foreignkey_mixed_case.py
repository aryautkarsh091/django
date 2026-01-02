"""
Test for ForeignKey with mixed-case app names.
Regression test for issue where makemigrations crashes for ForeignKey
with mixed-case app name.
"""
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class ForeignKeyMixedCaseAppTests(SimpleTestCase):

    def test_foreignkey_deconstruct_with_mixed_case_app_label(self):
        """
        Test that ForeignKey.deconstruct() preserves the case of the app_label
        when the remote_field.model is a string reference.
        Regression test for #31735.
        """
        # Manually test the deconstruct logic without needing a real app
        from django.db.models.fields.related import ForeignKey, ManyToOneRel

        # Simulate what happens when a ForeignKey has a string reference
        # with a mixed-case app label
        fk = ForeignKey(
            to='MixedCaseApp.Category',
            on_delete=models.CASCADE,
            name='category'
        )
        # Set up the remote_field.model as a string (as it would be before resolution)
        fk.remote_field.model = 'MixedCaseApp.Category'

        # Deconstruct the field
        name, path, args, kwargs = fk.deconstruct()

        # The 'to' argument should be 'MixedCaseApp.category' (preserving app_label case)
        # not 'mixedcaseapp.category' (which would happen with .lower())
        # This matches the format of label_lower: app_label.model_name
        self.assertEqual(kwargs['to'], 'MixedCaseApp.category')
        # Verify it's not incorrectly lowercasing the entire string
        self.assertNotEqual(kwargs['to'], 'mixedcaseapp.category')

    def test_foreignkey_deconstruct_with_underscore_mixed_case_app_label(self):
        """
        Test the specific case from the bug report where app label is 'DJ_RegLogin'.
        """
        from django.db.models.fields.related import ForeignKey

        # Simulate a ForeignKey with DJ_RegLogin app label
        fk = ForeignKey(
            to='DJ_RegLogin.Category',
            on_delete=models.CASCADE,
            name='category'
        )
        fk.remote_field.model = 'DJ_RegLogin.Category'

        # Deconstruct the field
        name, path, args, kwargs = fk.deconstruct()

        # The 'to' argument should preserve the app_label case
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')
        self.assertNotEqual(kwargs['to'], 'dj_reglogin.category')

    def test_foreignkey_deconstruct_without_app_label(self):
        """
        Test that ForeignKey.deconstruct() works correctly when the model
        reference doesn't contain a dot (no app label).
        """
        from django.db.models.fields.related import ForeignKey

        # Simulate a ForeignKey with just a model name (no app label)
        fk = ForeignKey(
            to='Category',
            on_delete=models.CASCADE,
            name='category'
        )
        fk.remote_field.model = 'Category'

        # Deconstruct the field
        name, path, args, kwargs = fk.deconstruct()

        # When there's no app label, the entire string should be lowercased
        self.assertEqual(kwargs['to'], 'category')

    @isolate_apps('model_fields')
    def test_foreignkey_deconstruct_with_model_object(self):
        """
        Test that ForeignKey.deconstruct() works correctly when the model
        is an actual model class (not a string).
        """
        class Category(models.Model):
            name = models.CharField(max_length=100)

            class Meta:
                app_label = 'MixedCaseApp'

        class Article(models.Model):
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'MixedCaseApp'

        # Get the field
        field = Article._meta.get_field('category')

        # Deconstruct the field
        name, path, args, kwargs = field.deconstruct()

        # When the model is a model class, it should use label_lower
        # which is 'app_label.model_name' (app_label preserves case, model_name is lowercase)
        self.assertEqual(kwargs['to'], 'MixedCaseApp.category')

    def test_onetoonefield_deconstruct_with_mixed_case_app_label(self):
        """
        Test that OneToOneField.deconstruct() also preserves the case of the app_label
        when the remote_field.model is a string reference.
        """
        from django.db.models.fields.related import OneToOneField

        # Simulate a OneToOneField with mixed-case app label
        o2o = OneToOneField(
            to='MixedCaseApp.Profile',
            on_delete=models.CASCADE,
            name='profile'
        )
        o2o.remote_field.model = 'MixedCaseApp.Profile'

        # Deconstruct the field
        name, path, args, kwargs = o2o.deconstruct()

        # The 'to' argument should preserve the app_label case
        self.assertEqual(kwargs['to'], 'MixedCaseApp.profile')
        self.assertNotEqual(kwargs['to'], 'mixedcaseapp.profile')
