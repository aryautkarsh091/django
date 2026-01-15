"""
Tests for allowing cleaned_data to overwrite fields' default values.

See: https://github.com/django/django/pull/7068/files#r289432409
"""
import datetime

from django import forms
from django.test import TestCase

from .models import PublicationDefaults


class CleanedDataOverwriteDefaultsTests(TestCase):
    """
    Tests that form.cleaned_data can overwrite a model field's default value,
    even when the field is not in the POST data.
    """

    def test_cleaned_data_overwrites_default_for_missing_field(self):
        """
        When a field is not included in the form fields but is set in
        cleaned_data (e.g., via clean()), it should override the model's
        default value.
        """
        class PartialPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published']

            def clean(self):
                cleaned_data = super().clean()
                # Set category to 2 (default is 3) via cleaned_data
                cleaned_data['category'] = 2
                # Set mode to 'de' (default is 'di') via cleaned_data
                cleaned_data['mode'] = 'de'
                return cleaned_data

        form = PartialPublicationForm(data={
            'title': 'Test Publication',
            'date_published': datetime.date.today(),
        })

        self.assertTrue(form.is_valid())
        instance = form.save()

        # These should be the values from cleaned_data, not the defaults
        self.assertEqual(instance.category, 2)  # not default 3
        self.assertEqual(instance.mode, 'de')  # not default 'di'

    def test_cleaned_data_overwrites_default_with_false(self):
        """
        Test that cleaned_data can set a boolean field to False, overwriting the default.
        The 'active' field defaults to True, so we test setting it to False.
        """
        class PartialPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published']

            def clean(self):
                cleaned_data = super().clean()
                # Set active to False (default is True)
                cleaned_data['active'] = False
                return cleaned_data

        form = PartialPublicationForm(data={
            'title': 'Test Publication',
            'date_published': datetime.date.today(),
        })

        self.assertTrue(form.is_valid())
        instance = form.save()
        self.assertFalse(instance.active)

    def test_cleaned_data_preserves_default_when_not_set(self):
        """
        Test that when cleaned_data doesn't set a value, the default is preserved.
        """
        class PartialPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published']

        form = PartialPublicationForm(data={
            'title': 'Test Publication',
            'date_published': datetime.date.today(),
        })

        self.assertTrue(form.is_valid())
        instance = form.save()

        # These should be the defaults since cleaned_data didn't set them
        self.assertEqual(instance.category, 3)  # default value
        self.assertEqual(instance.mode, 'di')  # default value

    def test_form_field_value_takes_precedence(self):
        """
        When a field IS in the form, its value should be used normally.
        """
        class FullPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published', 'category']

        form = FullPublicationForm(data={
            'title': 'Test Publication',
            'date_published': datetime.date.today(),
            'category': '1',  # Explicitly set to 1
        })

        self.assertTrue(form.is_valid())
        instance = form.save()

        # Should use the form value, not the default
        self.assertEqual(instance.category, 1)

    def test_cleaned_data_computed_from_other_field(self):
        """
        Test a realistic scenario where one field's value is derived from another.
        This is the use case mentioned in the issue description.
        """
        class DerivedFieldForm(forms.ModelForm):
            # Only include title in the form
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published']

            def clean(self):
                cleaned_data = super().clean()
                # Derive category from title (e.g., based on keywords)
                title = cleaned_data.get('title', '')
                if 'game' in title.lower():
                    cleaned_data['category'] = 1  # Games
                elif 'comic' in title.lower():
                    cleaned_data['category'] = 2  # Comics
                else:
                    cleaned_data['category'] = 3  # Novel
                return cleaned_data

        # Test with "game" in title
        form = DerivedFieldForm(data={
            'title': 'My Game Publication',
            'date_published': datetime.date.today(),
        })
        self.assertTrue(form.is_valid())
        instance = form.save()
        self.assertEqual(instance.category, 1)  # Games

        # Test with "comic" in title
        form = DerivedFieldForm(data={
            'title': 'My Comic Publication',
            'date_published': datetime.date.today(),
        })
        self.assertTrue(form.is_valid())
        instance = form.save()
        self.assertEqual(instance.category, 2)  # Comics
