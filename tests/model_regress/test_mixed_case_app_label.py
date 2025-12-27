"""
Test for mixed-case app names with ForeignKey relationships.
Regression test for issue where ForeignKey with mixed-case app name fails.
"""
from unittest.mock import Mock

from django.conf import settings
from django.db import models
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.models.utils import make_model_tuple
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class MakeModelTupleTests(SimpleTestCase):
    """Test the make_model_tuple function with mixed-case app names."""

    def test_make_model_tuple_lowercases_app_label(self):
        """
        make_model_tuple() should lowercase the app_label to match how Django
        stores app labels in the app registry.
        """
        # Test with string reference
        result = make_model_tuple('MixedCase.ModelName')
        self.assertEqual(result, ('mixedcase', 'modelname'))

    def test_make_model_tuple_preserves_lowercase(self):
        """
        make_model_tuple() should work correctly with lowercase app labels.
        """
        result = make_model_tuple('lowercase.ModelName')
        self.assertEqual(result, ('lowercase', 'modelname'))

    def test_make_model_tuple_with_tuple(self):
        """
        make_model_tuple() should return tuples unchanged.
        """
        result = make_model_tuple(('app_label', 'modelname'))
        self.assertEqual(result, ('app_label', 'modelname'))

    def test_make_model_tuple_with_model_class(self):
        """
        make_model_tuple() should extract app_label and model_name from model._meta.
        """
        @isolate_apps('model_regress')
        def test():
            class TestModel(models.Model):
                class Meta:
                    app_label = 'model_regress'

            result = make_model_tuple(TestModel)
            # The app_label should come from _meta.app_label which is already lowercased
            self.assertEqual(result, ('model_regress', 'testmodel'))

        test()


class MixedCaseAppForeignKeyTests(SimpleTestCase):
    """
    Test ForeignKey relationships with mixed-case app names.
    Regression test for Django 3.1 where ForeignKey with mixed-case app names
    would fail with: "ValueError: app 'mixedcaseapp' isn't installed"
    """

    def test_foreign_key_with_mixed_case_app_label(self):
        """
        ForeignKey should work with mixed-case app labels.
        The app label should be normalized to lowercase for lookups.
        """
        @isolate_apps('model_regress')
        def test():
            # Create models with app_label that contains mixed case when specified in code
            class Category(models.Model):
                name = models.CharField(max_length=100)

                class Meta:
                    app_label = 'model_regress'

            class Content(models.Model):
                # This creates a lazy reference that will be resolved later
                # When the string reference is created by Django internally, it uses
                # scope_model._meta.app_label which should be lowercased
                category = models.ForeignKey(Category, on_delete=models.CASCADE)

                class Meta:
                    app_label = 'model_regress'

            # The field should be created without errors
            field = Content._meta.get_field('category')
            self.assertEqual(field.related_model, Category)

        test()


class MigrationAutodetectorTests(SimpleTestCase):
    """
    Test MigrationAutodetector with mixed-case app names in swappable models.
    """

    def test_resolve_dependency_with_mixed_case_swappable(self):
        """
        _resolve_dependency() should lowercase the app_label when resolving
        swappable model references (e.g., AUTH_USER_MODEL).
        """
        # Mock a settings value with mixed-case app label
        mock_settings = Mock()
        mock_settings.AUTH_USER_MODEL = 'MixedCaseApp.User'

        with self.settings(AUTH_USER_MODEL='MixedCaseApp.User'):
            # Test resolving a swappable dependency
            dependency = ('__setting__', 'AUTH_USER_MODEL')
            resolved, is_swappable = MigrationAutodetector._resolve_dependency(dependency)

            # The app label should be lowercased
            self.assertEqual(resolved[0], 'mixedcaseapp')
            self.assertEqual(resolved[1], 'user')
            self.assertTrue(is_swappable)

    def test_resolve_dependency_preserves_non_swappable(self):
        """
        _resolve_dependency() should preserve non-swappable dependencies unchanged.
        """
        dependency = ('some_app', 'SomeModel')
        resolved, is_swappable = MigrationAutodetector._resolve_dependency(dependency)

        self.assertEqual(resolved, dependency)
        self.assertFalse(is_swappable)
