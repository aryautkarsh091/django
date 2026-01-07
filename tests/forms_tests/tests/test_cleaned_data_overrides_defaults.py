"""
Tests for allowing cleaned_data to overwrite fields' default values.

This addresses the issue where cleaned_data modifications in clean() methods
cannot override model field defaults when the field is not included in the form.
"""
import datetime

from django.forms import ModelForm
from django.test import TestCase

from ..models import Defaults


class CleanedDataOverridesDefaultsTests(TestCase):
    """Test that cleaned_data can override model field defaults."""

    def test_cleaned_data_overrides_default_when_field_not_in_form(self):
        """
        Test that cleaned_data can override a model field's default value
        when the field is not included in the form but is set in clean().

        This is useful when you want to derive a field's value from another
        field in a clean() method without exposing it in the form.
        """
        class DefaultsFormWithClean(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name']  # 'value' is NOT in the form

            def clean(self):
                cleaned_data = super().clean()
                # Derive 'value' from 'name' even though it's not in the form
                if cleaned_data.get('name', '').startswith('special'):
                    cleaned_data['value'] = 999
                else:
                    cleaned_data['value'] = 100
                return cleaned_data

        # Submit form with only 'name' field
        # The field 'value' has a default of 42 on the model
        form = DefaultsFormWithClean(data={'name': 'special case'})
        self.assertTrue(form.is_valid())

        # The clean method set value to 999 in cleaned_data
        self.assertEqual(form.cleaned_data['value'], 999)

        # Save and verify the cleaned_data value was used, not the default
        obj = form.save()
        self.assertEqual(obj.name, 'special case')
        self.assertEqual(obj.value, 999)

    def test_default_used_when_cleaned_data_equals_default(self):
        """
        Test that the default is left alone when cleaned_data contains
        the same value as the default.
        """
        class DefaultsFormWithClean(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name']

            def clean(self):
                cleaned_data = super().clean()
                # Explicitly set value to the default
                cleaned_data['value'] = 42
                return cleaned_data

        # Submit form without 'value' field
        form = DefaultsFormWithClean(data={'name': 'test'})
        self.assertTrue(form.is_valid())

        # The clean method set value to 42 (the default)
        self.assertEqual(form.cleaned_data['value'], 42)

        # Save and verify the default was used
        obj = form.save()
        self.assertEqual(obj.value, 42)

    def test_cleaned_data_overrides_date_default(self):
        """
        Test that cleaned_data can override a DateField's default value.
        """
        class DefaultsFormWithDateClean(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name']  # 'def_date' not in form

            def clean(self):
                cleaned_data = super().clean()
                # Set a different date
                cleaned_data['def_date'] = datetime.date(2020, 5, 15)
                return cleaned_data

        # Submit form without 'def_date' field
        # The field has a default of 1980-01-01
        form = DefaultsFormWithDateClean(data={'name': 'test date'})
        self.assertTrue(form.is_valid())

        # The clean method set a custom date
        self.assertEqual(form.cleaned_data['def_date'], datetime.date(2020, 5, 15))

        # Save and verify the cleaned_data value was used
        obj = form.save()
        self.assertEqual(obj.def_date, datetime.date(2020, 5, 15))

    def test_field_in_form_with_post_data_can_be_overridden(self):
        """
        Test that when a field IS in the form and POST data, cleaned_data can still override it.
        """
        class DefaultsFormWithClean(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name', 'value']

            def clean(self):
                cleaned_data = super().clean()
                # Override the POST value in clean()
                cleaned_data['value'] = 999
                return cleaned_data

        # Submit form WITH 'value' field in POST data
        form = DefaultsFormWithClean(data={'name': 'test', 'value': '55'})
        self.assertTrue(form.is_valid())

        # The clean method overrode the value from 55 to 999
        self.assertEqual(form.cleaned_data['value'], 999)

        # Save and verify the cleaned_data value was used
        obj = form.save()
        self.assertEqual(obj.value, 999)

    def test_cleaned_data_zero_overrides_default(self):
        """
        Test that cleaned_data can set a field to 0, overriding a default.
        """
        class DefaultsFormWithClean(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name']

            def clean(self):
                cleaned_data = super().clean()
                # Set value to 0, which is different from default of 42
                cleaned_data['value'] = 0
                return cleaned_data

        form = DefaultsFormWithClean(data={'name': 'zero value'})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['value'], 0)

        obj = form.save()
        self.assertEqual(obj.value, 0)

    def test_multiple_fields_with_defaults(self):
        """
        Test that multiple fields with defaults can be overridden in cleaned_data.
        """
        class DefaultsFormMultiClean(ModelForm):
            class Meta:
                model = Defaults
                fields = []  # No fields in form

            def clean(self):
                cleaned_data = super().clean()
                # Override multiple defaults
                cleaned_data['name'] = 'overridden name'
                cleaned_data['value'] = 100
                cleaned_data['def_date'] = datetime.date(2021, 12, 25)
                return cleaned_data

        # Submit form without any fields
        form = DefaultsFormMultiClean(data={})
        self.assertTrue(form.is_valid())

        # Verify all cleaned_data overrides
        self.assertEqual(form.cleaned_data['name'], 'overridden name')
        self.assertEqual(form.cleaned_data['value'], 100)
        self.assertEqual(form.cleaned_data['def_date'], datetime.date(2021, 12, 25))

        # Save and verify all values were used
        obj = form.save()
        self.assertEqual(obj.name, 'overridden name')
        self.assertEqual(obj.value, 100)
        self.assertEqual(obj.def_date, datetime.date(2021, 12, 25))
