from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class ForeignKeyDeconstructTests(SimpleTestCase):
    """Tests for ForeignKey field deconstruction with mixed-case app labels."""

    @isolate_apps('model_fields')
    def test_deconstruct_foreign_key_mixed_case_app(self):
        """
        ForeignKey.deconstruct() should preserve the case of app labels
        when the to= parameter is a string reference.
        """
        class Category(models.Model):
            class Meta:
                app_label = 'MixedCaseApp'

        class Article(models.Model):
            # Using a bare model name - will be resolved to 'MixedCaseApp.Category'
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'MixedCaseApp'

        field = Article._meta.get_field('category')
        name, path, args, kwargs = field.deconstruct()
        # The 'to' parameter should preserve the app label case
        # but lowercase the model name
        self.assertEqual(kwargs['to'], 'MixedCaseApp.category')

    @isolate_apps('model_fields')
    def test_deconstruct_foreign_key_string_reference_mixed_case(self):
        """
        ForeignKey.deconstruct() should preserve the case when using
        a string reference with a mixed-case app label.
        """
        class Article(models.Model):
            # Using a string reference with mixed-case app label
            category = models.ForeignKey('MixedCaseApp.Category', on_delete=models.CASCADE)

            class Meta:
                app_label = 'MixedCaseApp'

        # Manually set the remote_field.model as a string since Category doesn't exist
        field = Article._meta.get_field('category')
        field.remote_field.model = 'MixedCaseApp.Category'

        name, path, args, kwargs = field.deconstruct()
        # The 'to' parameter should preserve the app label case
        # but lowercase the model name
        self.assertEqual(kwargs['to'], 'MixedCaseApp.category')


class ManyToManyFieldDeconstructTests(SimpleTestCase):
    """Tests for ManyToManyField deconstruction with mixed-case app labels."""

    @isolate_apps('model_fields')
    def test_deconstruct_many_to_many_mixed_case_app(self):
        """
        ManyToManyField.deconstruct() should preserve the case of app labels.
        """
        class Tag(models.Model):
            class Meta:
                app_label = 'MixedCaseApp'

        class Article(models.Model):
            tags = models.ManyToManyField(Tag)

            class Meta:
                app_label = 'MixedCaseApp'

        field = Article._meta.get_field('tags')
        name, path, args, kwargs = field.deconstruct()
        # This should preserve the original case
        self.assertEqual(kwargs['to'], 'MixedCaseApp.Tag')

    @isolate_apps('model_fields')
    def test_deconstruct_foreign_key_reproduces_issue(self):
        """
        Regression test for issue where ForeignKey with a mixed-case app name
        like 'DJ_RegLogin' would incorrectly lowercase the entire reference
        during deconstruction, causing "app 'dj_reglogin' isn't installed" errors.
        """
        class Category(models.Model):
            title = models.CharField(max_length=100)

            class Meta:
                app_label = 'DJ_RegLogin'

        class Content(models.Model):
            # Using bare model name - will be resolved to 'DJ_RegLogin.Category'
            category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = 'DJ_RegLogin'

        field = Content._meta.get_field('category')
        name, path, args, kwargs = field.deconstruct()
        # The 'to' parameter should preserve app label case: 'DJ_RegLogin.category'
        # NOT lowercase the entire string to 'dj_reglogin.category'
        self.assertEqual(kwargs['to'], 'DJ_RegLogin.category')
        # Ensure app label is NOT fully lowercased
        self.assertNotEqual(kwargs['to'], 'dj_reglogin.category')
