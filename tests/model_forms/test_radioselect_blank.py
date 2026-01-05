"""
Tests for RadioSelect widget with blank=False on foreign keys.
This test ensures that RadioSelect widgets don't show a blank option
when the field is required (blank=False).
"""

from django import forms
from django.test import TestCase

from .models import Award, Character


class RadioSelectBlankTests(TestCase):
    """Test that RadioSelect doesn't present a blank option for required fields."""

    @classmethod
    def setUpTestData(cls):
        cls.char1 = Character.objects.create(username='Hero', last_action='2024-01-01 00:00:00')
        cls.char2 = Character.objects.create(username='Villain', last_action='2024-01-01 00:00:00')

    def test_radioselect_required_no_blank_option(self):
        """
        RadioSelect widget for a required foreign key (blank=False) should not
        show a blank option.
        """
        class AwardForm(forms.ModelForm):
            class Meta:
                model = Award
                fields = ['name', 'character']
                widgets = {'character': forms.RadioSelect()}

        form = AwardForm()
        rendered_form = str(form['character'])

        # Should not contain the blank option "-------"
        self.assertNotIn('---------', rendered_form)
        # Should not have a checked radio button initially
        self.assertNotIn('checked', rendered_form)
        # Should contain both character options (using their string representation)
        self.assertIn(f'value="{self.char1.pk}"', rendered_form)
        self.assertIn(f'value="{self.char2.pk}"', rendered_form)
        # Should have exactly 2 radio inputs (one for each character, no blank option)
        self.assertEqual(rendered_form.count('type="radio"'), 2)

    def test_radioselect_optional_has_blank_option(self):
        """
        RadioSelect widget for an optional foreign key (blank=True) should
        still show a blank option.
        """
        class ModifiedAward(Award):
            class Meta:
                proxy = True

        # Create a form field with blank=True by overriding the field
        class AwardFormOptional(forms.ModelForm):
            character = forms.ModelChoiceField(
                queryset=Character.objects.all(),
                required=False,
                widget=forms.RadioSelect()
            )

            class Meta:
                model = ModifiedAward
                fields = ['name', 'character']

        form = AwardFormOptional()
        rendered_form = str(form['character'])

        # Should contain the blank option
        self.assertIn('---------', rendered_form)

    def test_radioselect_required_with_initial_no_blank_option(self):
        """
        RadioSelect widget for a required foreign key with initial value
        should not show a blank option.
        """
        class AwardForm(forms.ModelForm):
            class Meta:
                model = Award
                fields = ['name', 'character']
                widgets = {'character': forms.RadioSelect()}

        form = AwardForm(initial={'character': self.char1})
        rendered_form = str(form['character'])

        # Should not contain the blank option
        self.assertNotIn('---------', rendered_form)
        # Should have the initial value checked
        self.assertIn('checked', rendered_form)

    def test_select_widget_required_has_blank_option(self):
        """
        Regular Select widget for a required foreign key should still
        show a blank option (this is the idiomatic behavior for <select>).
        """
        class AwardForm(forms.ModelForm):
            class Meta:
                model = Award
                fields = ['name', 'character']
                # Using default Select widget

        form = AwardForm()
        rendered_form = str(form['character'])

        # Select widget should still have blank option
        self.assertIn('---------', rendered_form)

    def test_modelchoicefield_direct_radioselect_class(self):
        """
        Test ModelChoiceField with RadioSelect passed as a class.
        """
        field = forms.ModelChoiceField(
            queryset=Character.objects.all(),
            required=True,
            widget=forms.RadioSelect
        )

        # Should not have empty_label for required field with RadioSelect
        self.assertIsNone(field.empty_label)

    def test_modelchoicefield_direct_radioselect_instance(self):
        """
        Test ModelChoiceField with RadioSelect passed as an instance.
        """
        field = forms.ModelChoiceField(
            queryset=Character.objects.all(),
            required=True,
            widget=forms.RadioSelect()
        )

        # Should not have empty_label for required field with RadioSelect
        self.assertIsNone(field.empty_label)

    def test_modelchoicefield_select_widget_has_empty_label(self):
        """
        Test ModelChoiceField with Select widget should have empty_label.
        """
        field = forms.ModelChoiceField(
            queryset=Character.objects.all(),
            required=True,
            widget=forms.Select
        )

        # Should have empty_label for required field with Select widget
        self.assertEqual(field.empty_label, '---------')
