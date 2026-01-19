"""
Test that RadioSelect widgets don't show blank option for required foreign keys.
"""
from django import forms
from django.test import TestCase

from .models import Category, Writer


class RadioSelectBlankOptionTests(TestCase):
    """Test RadioSelect blank option behavior for foreign key fields."""

    @classmethod
    def setUpTestData(cls):
        cls.c1 = Category.objects.create(name='First', slug='first', url='first')
        cls.c2 = Category.objects.create(name='Second', slug='second', url='second')

    def test_radioselect_blank_false_no_blank_option(self):
        """
        RadioSelect should not include blank option for required fields.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=True,
                widget=forms.RadioSelect
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should not include blank option
        self.assertEqual(len(choices), 2)
        self.assertEqual(choices[0][1], 'First')
        self.assertEqual(choices[1][1], 'Second')

        # Check rendered HTML doesn't have a blank option
        html = form.as_p()
        self.assertNotIn('---------', html)
        self.assertNotIn('value=""', html)

    def test_radioselect_required_false_has_blank_option(self):
        """
        RadioSelect should include blank option for optional fields.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=False,
                widget=forms.RadioSelect
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should include blank option
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')
        self.assertEqual(choices[1][1], 'First')
        self.assertEqual(choices[2][1], 'Second')

    def test_radioselect_with_initial_value(self):
        """
        RadioSelect with initial value and required=True should not show blank.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=True,
                initial=self.c1,
                widget=forms.RadioSelect
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should not include blank option even with initial
        self.assertEqual(len(choices), 2)
        self.assertNotEqual(choices[0][0], '')

    def test_select_widget_still_has_blank_for_required(self):
        """
        Regular Select widget should still show blank option for required fields
        (existing behavior should be preserved).
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=True,
                widget=forms.Select
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Select widget should still have blank option for required fields
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_radioselect_widget_instance(self):
        """
        RadioSelect passed as instance should not show blank for required fields.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=True,
                widget=forms.RadioSelect()
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should not include blank option
        self.assertEqual(len(choices), 2)
        self.assertNotEqual(choices[0][0], '')

    def test_radioselect_widget_class(self):
        """
        RadioSelect passed as class should not show blank for required fields.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=True,
                widget=forms.RadioSelect
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should not include blank option
        self.assertEqual(len(choices), 2)
        self.assertNotEqual(choices[0][0], '')

    def test_radioselect_custom_empty_label_required(self):
        """
        Custom empty_label with RadioSelect and required=True should be ignored.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=True,
                empty_label="Choose one",
                widget=forms.RadioSelect
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should not include blank option even with custom empty_label
        self.assertEqual(len(choices), 2)
        self.assertNotEqual(choices[0][0], '')
        for value, label in choices:
            self.assertNotEqual(label, "Choose one")

    def test_radioselect_custom_empty_label_not_required(self):
        """
        Custom empty_label with RadioSelect and required=False should be shown.
        """
        class TestForm(forms.Form):
            category = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                required=False,
                empty_label="Choose one",
                widget=forms.RadioSelect
            )

        form = TestForm()
        choices = list(form.fields['category'].choices)

        # Should include custom blank option
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], 'Choose one')
