"""
Tests for allowing cleaned_data to overwrite field defaults.

This tests the fix for the issue where form.cleaned_data cannot overwrite
model field defaults when the field is not in the POST data.
"""
from django import forms
from django.test import TestCase

from .models import ModelWithDefaults


class ModelWithDefaultsForm(forms.ModelForm):
    """Form that only includes the 'name' field, not 'derived_field'"""
    class Meta:
        model = ModelWithDefaults
        fields = ['name']

    def clean(self):
        cleaned_data = super().clean()
        # Set derived_field based on name (simulating a computed field)
        if 'name' in cleaned_data:
            cleaned_data['derived_field'] = f"derived_{cleaned_data['name']}"
        return cleaned_data


class ModelWithDefaultsFormWithOptional(forms.ModelForm):
    """Form that includes both 'name' and 'optional_field'"""
    class Meta:
        model = ModelWithDefaults
        fields = ['name', 'optional_field']


class CleanedDataOverwriteDefaultsTests(TestCase):
    """
    Test that cleaned_data can overwrite field defaults.
    """

    def test_cleaned_data_overrides_default_for_field_not_on_form(self):
        """
        Test that when a field is not on the form but is added to cleaned_data
        in the clean() method, its value should be used instead of the model's
        default value.
        """
        form = ModelWithDefaultsForm({
            'name': 'test_name',
        })
        self.assertTrue(form.is_valid(), form.errors)

        # The form's clean() method should have added 'derived_field' to cleaned_data
        self.assertIn('derived_field', form.cleaned_data)
        self.assertEqual(form.cleaned_data['derived_field'], 'derived_test_name')

        # Save the instance
        instance = form.save()

        # The derived_field should have the value from cleaned_data, not the default
        self.assertEqual(instance.derived_field, 'derived_test_name')
        self.assertNotEqual(instance.derived_field, 'default_value')

    def test_field_on_form_with_default_when_provided_empty(self):
        """
        Test that when a field is on the form and an empty value is provided,
        that empty value is used.
        """
        form = ModelWithDefaultsFormWithOptional({
            'name': 'test_name',
            'optional_field': '',  # Empty string (field present but empty)
        })
        self.assertTrue(form.is_valid(), form.errors)

        instance = form.save()

        # Since optional_field was provided (even if empty), it should be saved as empty
        self.assertEqual(instance.optional_field, '')

    def test_field_on_form_with_default_when_provided(self):
        """
        Test that when a field is on the form and a value is provided,
        that value is used.
        """
        form = ModelWithDefaultsFormWithOptional({
            'name': 'test_name',
            'optional_field': 'custom_value',
        })
        self.assertTrue(form.is_valid(), form.errors)

        instance = form.save()

        # The provided value should be used
        self.assertEqual(instance.optional_field, 'custom_value')

    def test_multiple_saves_with_cleaned_data_override(self):
        """
        Test that the cleaned_data override works consistently across multiple saves.
        """
        # First save
        form1 = ModelWithDefaultsForm({
            'name': 'first',
        })
        self.assertTrue(form1.is_valid())
        instance1 = form1.save()
        self.assertEqual(instance1.derived_field, 'derived_first')

        # Second save with different data
        form2 = ModelWithDefaultsForm({
            'name': 'second',
        })
        self.assertTrue(form2.is_valid())
        instance2 = form2.save()
        self.assertEqual(instance2.derived_field, 'derived_second')

        # Verify both instances are different
        self.assertNotEqual(instance1.pk, instance2.pk)

    def test_update_existing_instance_with_cleaned_data_override(self):
        """
        Test that cleaned_data override works when updating an existing instance.
        """
        # Create an instance
        instance = ModelWithDefaults.objects.create(
            name='original',
            derived_field='original_derived',
        )

        # Update it using the form
        form = ModelWithDefaultsForm({
            'name': 'updated',
        }, instance=instance)
        self.assertTrue(form.is_valid())
        updated_instance = form.save()

        # The derived_field should be updated from cleaned_data
        self.assertEqual(updated_instance.pk, instance.pk)
        self.assertEqual(updated_instance.derived_field, 'derived_updated')
        self.assertEqual(updated_instance.name, 'updated')

    def test_cleaned_data_empty_value_overrides_default(self):
        """
        Test that even an empty string in cleaned_data should override the default.
        """
        class FormWithEmpty(forms.ModelForm):
            class Meta:
                model = ModelWithDefaults
                fields = ['name']

            def clean(self):
                cleaned_data = super().clean()
                # Explicitly set derived_field to empty string
                cleaned_data['derived_field'] = ''
                return cleaned_data

        form = FormWithEmpty({
            'name': 'test',
        })
        self.assertTrue(form.is_valid())
        instance = form.save()

        # Even though the default is 'default_value', empty string from cleaned_data
        # should be used
        self.assertEqual(instance.derived_field, '')
