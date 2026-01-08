from django.forms import ModelForm
from django.test import TestCase
from ..models import Defaults


class DefaultsModelFormWithClean(ModelForm):
    class Meta:
        model = Defaults
        fields = ['name', 'value']

    def clean(self):
        cleaned_data = super().clean()
        # Override the value field in cleaned_data, even though it wasn't in the form data
        cleaned_data['value'] = 999
        return cleaned_data


class TestCleanedDataOverwritesDefaults(TestCase):
    """Test that cleaned_data can overwrite model field defaults."""

    def test_cleaned_data_overwrite_field_with_data(self):
        """
        When a field is in the form data, modifications to cleaned_data
        in clean() method should be applied to the instance.
        """
        # Submit a form with a field that has value 99
        form_data = {'name': 'test', 'value': '99'}
        form = DefaultsModelFormWithClean(form_data)
        self.assertTrue(form.is_valid())

        # The cleaned_data should have value=999 from our clean() method
        self.assertEqual(form.cleaned_data['value'], 999)

        # Save without committing
        instance = form.save(commit=False)

        # The instance should have value=999, not 99 from the form data
        self.assertEqual(instance.value, 999,
                         "cleaned_data['value'] = 999 should overwrite form data")

    def test_cleaned_data_overwrite_field_default_when_omitted(self):
        """
        When a field is NOT in the form data (widget value_omitted_from_data)
        and the field has a default value on the model, modifications to
        cleaned_data in clean() method should still be applied to the instance.

        This is the bug fix - previously, if a field wasn't submitted and
        had a default, construct_instance would skip it entirely, ignoring
        any modifications to cleaned_data.
        """
        from django.forms import HiddenInput

        # Create a form that doesn't include 'value' in fields that render
        class DefaultsFormValueHidden(ModelForm):
            class Meta:
                model = Defaults
                fields = ['name', 'value']

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Hide the value field and make it not required so it doesn't
                # need to be in the form data
                self.fields['value'].widget = HiddenInput()
                self.fields['value'].required = False

            def clean(self):
                cleaned_data = super().clean()
                # Override value even though it's a hidden field that wasn't submitted
                cleaned_data['value'] = 999
                return cleaned_data

        # Submit a form WITHOUT the hidden field in the data
        # (simulating it wasn't in the form rendering)
        form_data = {'name': 'test'}
        form = DefaultsFormValueHidden(form_data)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")

        # The cleaned_data should have value=999 from our clean() method
        self.assertEqual(form.cleaned_data['value'], 999)

        # Save without committing
        instance = form.save(commit=False)

        # The instance should have value=999, not 42 from the model default
        # This is where the bug manifests - without the fix, instance.value would be 42
        self.assertEqual(instance.value, 999,
                         "cleaned_data['value'] = 999 should overwrite model default")
