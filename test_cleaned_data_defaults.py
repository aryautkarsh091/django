import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

django.setup()

from django.forms import ModelForm
from django.test import TestCase
from tests.forms_tests.models import Defaults


class TestCleanedDataOverwritesDefaults(TestCase):
    """Test that cleaned_data can overwrite model field defaults."""

    def test_cleaned_data_overwrite_field_default(self):
        """
        When a field has a default value on the model and is not included
        in the form data, modifications to cleaned_data in clean() method
        should be applied to the instance.
        """
        class DefaultsModelFormWithClean(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name', 'value']
            
            def clean(self):
                cleaned_data = super().clean()
                cleaned_data['value'] = 999
                return cleaned_data

        # Submit a form with only name, value is not submitted but has default=42
        form_data = {'name': 'test'}
        form = DefaultsModelFormWithClean(form_data)
        self.assertTrue(form.is_valid())
        
        # The cleaned_data should have value=999 from our clean() method
        self.assertEqual(form.cleaned_data['value'], 999)
        
        # Save without committing
        instance = form.save(commit=False)
        
        # The instance should have value=999, not 42 from the model default
        self.assertEqual(instance.value, 999, 
                         "cleaned_data['value'] = 999 should overwrite model default")


if __name__ == '__main__':
    import unittest
    unittest.main()
