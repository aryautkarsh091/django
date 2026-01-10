"""
Tests for django.db.models.utils
"""
from django.db.models.utils import make_model_tuple
from django.test import SimpleTestCase


class MakeModelTupleTests(SimpleTestCase):
    """
    Tests for the make_model_tuple function.
    """

    def test_string_with_lowercase_app_label(self):
        """make_model_tuple handles lowercase app_label.ModelName strings"""
        result = make_model_tuple('myapp.MyModel')
        self.assertEqual(result, ('myapp', 'mymodel'))

    def test_string_with_mixed_case_app_label(self):
        """
        make_model_tuple normalizes mixed-case app labels to lowercase.
        This ensures consistency with app registry lookups which use
        lowercase labels.

        Regression test for issue where ForeignKey with a mixed-case app name
        would fail with "app 'MixedCase' isn't installed" error, even though
        the app was installed.
        """
        result = make_model_tuple('MixedCase_App.MyModel')
        self.assertEqual(result, ('mixedcase_app', 'mymodel'))

    def test_string_with_uppercase_app_label(self):
        """make_model_tuple normalizes uppercase app labels to lowercase"""
        result = make_model_tuple('MYAPP.MyModel')
        self.assertEqual(result, ('myapp', 'mymodel'))

    def test_tuple_passthrough(self):
        """make_model_tuple returns tuples unchanged"""
        result = make_model_tuple(('myapp', 'mymodel'))
        self.assertEqual(result, ('myapp', 'mymodel'))

    def test_invalid_string_format(self):
        """make_model_tuple raises ValueError for invalid string format"""
        with self.assertRaises(ValueError) as cm:
            make_model_tuple('InvalidFormat')
        self.assertIn("must be of the form 'app_label.ModelName'", str(cm.exception))

    def test_invalid_tuple_format(self):
        """make_model_tuple raises ValueError for invalid tuple format"""
        with self.assertRaises(ValueError):
            make_model_tuple(('single_element',))
