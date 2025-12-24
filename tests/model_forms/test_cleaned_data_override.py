"""
Tests for allowing cleaned_data to overwrite model field defaults.
Regression tests for the issue where cleaned_data modifications in clean()
method are ignored when fields have defaults and aren't in the POST data.
"""
import datetime
from django import forms
from django.test import TestCase
from .models import PublicationDefaults


class CleanedDataOverrideTests(TestCase):
    """Test that cleaned_data can overwrite field defaults."""

    def test_cleaned_data_overrides_field_default(self):
        """
        Test that a value set in cleaned_data overrides a field's default
        even when the field wasn't in the POST data.
        """
        class PubForm(forms.ModelForm):
            # Make mode optional so it doesn't have to be in POST
            mode = forms.CharField(max_length=2, required=False)

            class Meta:
                model = PublicationDefaults
                fields = ['title', 'mode']

            def clean(self):
                cleaned_data = super().clean()
                # Simulate computing 'mode' from another field or external source
                # even though 'mode' wasn't in the POST data
                if cleaned_data.get('title'):
                    cleaned_data['mode'] = 'de'  # Override the default 'di'
                return cleaned_data

        # Submit form with only 'title', 'mode' is not in POST data
        form = PubForm({'title': 'Test Article'})
        self.assertTrue(form.is_valid())
        instance = form.save(commit=False)

        # The mode should be 'de' from cleaned_data, not 'di' from the default
        self.assertEqual(instance.mode, 'de')

    def test_cleaned_data_overrides_callable_default(self):
        """
        Test that cleaned_data can override a callable default value.
        """
        class PubForm(forms.ModelForm):
            category = forms.IntegerField(required=False)

            class Meta:
                model = PublicationDefaults
                fields = ['title', 'category']

            def clean(self):
                cleaned_data = super().clean()
                # Override the default category (3) with a computed value
                if cleaned_data.get('title'):
                    cleaned_data['category'] = 1  # Games instead of Novel (default 3)
                return cleaned_data

        form = PubForm({'title': 'Test Article'})
        self.assertTrue(form.is_valid())
        instance = form.save(commit=False)

        # The category should be 1 from cleaned_data, not 3 from the default
        self.assertEqual(instance.category, 1)

    def test_cleaned_data_overrides_date_default(self):
        """
        Test that cleaned_data can override a date field with a callable default.
        """
        class PubForm(forms.ModelForm):
            date_published = forms.DateField(required=False)

            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published']

            def clean(self):
                cleaned_data = super().clean()
                # Set a specific date instead of using today() default
                if cleaned_data.get('title'):
                    cleaned_data['date_published'] = datetime.date(2020, 1, 1)
                return cleaned_data

        form = PubForm({'title': 'Test Article'})
        self.assertTrue(form.is_valid())
        instance = form.save(commit=False)

        # The date should be 2020-01-01 from cleaned_data, not today()
        self.assertEqual(instance.date_published, datetime.date(2020, 1, 1))

    def test_empty_cleaned_data_still_uses_default(self):
        """
        Test that if a field is not in cleaned_data at all, the default is used.
        """
        class PubForm(forms.ModelForm):
            mode = forms.CharField(max_length=2, required=False)

            class Meta:
                model = PublicationDefaults
                fields = ['title', 'mode']

        # Submit form with only 'title', 'mode' not in POST and not set in clean()
        form = PubForm({'title': 'Test Article'})
        self.assertTrue(form.is_valid())
        instance = form.save(commit=False)

        # The mode should use the default 'di'
        self.assertEqual(instance.mode, 'di')

    def test_checkbox_field_behavior_unchanged(self):
        """
        Test that checkbox fields still work correctly (they never appear
        in POST data when unchecked, so their behavior should be different).
        """
        class PubForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'active']

        # Submit form without 'active' checkbox checked
        form = PubForm({'title': 'Test Article'})
        self.assertTrue(form.is_valid())
        instance = form.save(commit=False)

        # The active field should be False (unchecked), not True (default)
        # This is the existing behavior for checkboxes
        self.assertFalse(instance.active)

    def test_explicit_different_value_in_cleaned_data_respected(self):
        """
        Test that explicitly setting a field to a non-default value in cleaned_data
        is respected even when the field has a default and wasn't in POST data.

        Note: Setting a CharField to empty string when it's not in POST data is
        indistinguishable from the field's natural empty value, so that specific
        case uses the model default. This test uses a non-empty different value.
        """
        class PubForm(forms.ModelForm):
            mode = forms.CharField(max_length=2, required=False)

            class Meta:
                model = PublicationDefaults
                fields = ['title', 'mode']

            def clean(self):
                cleaned_data = super().clean()
                # Explicitly set mode to a different value
                if cleaned_data.get('title'):
                    cleaned_data['mode'] = 'de'  # Different from default 'di'
                return cleaned_data

        form = PubForm({'title': 'Test Article'})
        self.assertTrue(form.is_valid())
        instance = form.save(commit=False)

        # The mode should be 'de' from cleaned_data, not 'di' (the default)
        self.assertEqual(instance.mode, 'de')
