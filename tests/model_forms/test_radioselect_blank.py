"""
Tests for ModelForm RadioSelect widget with blank=False on ForeignKey fields.
"""
from django import forms
from django.forms.widgets import RadioSelect
from django.test import TestCase

from .models import Category


class RadioSelectBlankTests(TestCase):
    """Test that RadioSelect doesn't show blank option when field is required."""

    @classmethod
    def setUpTestData(cls):
        cls.c1 = Category.objects.create(name='First', slug='first', url='first')
        cls.c2 = Category.objects.create(name='Second', slug='second', url='second')
        cls.c3 = Category.objects.create(name='Third', slug='third', url='third')

    def test_radioselect_required_no_blank_option(self):
        """
        RadioSelect widget for a required ModelChoiceField should not
        present a blank option, unlike Select widget.
        """
        # Create a ModelChoiceField with RadioSelect widget and required=True
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True
        )

        # The field should not have an empty_label
        self.assertIsNone(field.empty_label)

        # Check the choices - should not include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # Only 3 categories, no blank
        self.assertNotIn(('', '---------'), choices)
        self.assertEqual(choices[0][0], self.c1.pk)
        self.assertEqual(choices[1][0], self.c2.pk)
        self.assertEqual(choices[2][0], self.c3.pk)

    def test_radioselect_required_with_initial_no_blank_option(self):
        """
        RadioSelect widget for a required ModelChoiceField with initial value
        should not present a blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True,
            initial=self.c1
        )

        # The field should not have an empty_label
        self.assertIsNone(field.empty_label)

        # Check the choices - should not include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # Only 3 categories, no blank
        self.assertNotIn(('', '---------'), choices)

    def test_radioselect_not_required_has_blank_option(self):
        """
        RadioSelect widget for a non-required ModelChoiceField should
        present a blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=False
        )

        # The field should have an empty_label
        self.assertEqual(field.empty_label, '---------')

        # Check the choices - should include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 4)  # 3 categories + blank
        self.assertEqual(choices[0], ('', '---------'))
        self.assertEqual(choices[1][0], self.c1.pk)

    def test_select_widget_required_has_blank_option(self):
        """
        Select widget for a required ModelChoiceField without initial value
        should present a blank option (for idiomatic HTML).
        """
        # Create a ModelChoiceField with default Select widget and required=True
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True
        )

        # The field SHOULD have an empty_label (different from RadioSelect)
        self.assertEqual(field.empty_label, '---------')

        # Check the choices - should include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 4)  # 3 categories + blank
        self.assertEqual(choices[0], ('', '---------'))

    def test_select_widget_required_with_initial_no_blank_option(self):
        """
        Select widget for a required ModelChoiceField with initial value
        should not present a blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True,
            initial=self.c1
        )

        # The field should not have an empty_label when initial is set
        self.assertIsNone(field.empty_label)

        # Check the choices - should not include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # Only 3 categories, no blank

    def test_radioselect_widget_class_not_instance(self):
        """
        Test that RadioSelect widget class (not instance) also doesn't show
        blank option for required field.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect,  # Class, not instance
            required=True
        )

        # The field should not have an empty_label
        self.assertIsNone(field.empty_label)

        # Check the choices - should not include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # Only 3 categories, no blank
        self.assertNotIn(('', '---------'), choices)

    def test_radioselect_subclass(self):
        """
        Test that a subclass of RadioSelect also doesn't show blank option
        for required field.
        """
        class CustomRadioSelect(RadioSelect):
            pass

        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=CustomRadioSelect(),
            required=True
        )

        # The field should not have an empty_label
        self.assertIsNone(field.empty_label)

        # Check the choices - should not include a blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # Only 3 categories, no blank

    def test_radioselect_custom_empty_label(self):
        """
        Test that a custom empty_label is respected for non-required fields.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=False,
            empty_label="Choose one"
        )

        # The field should have the custom empty_label
        self.assertEqual(field.empty_label, 'Choose one')

        # Check the choices - should include the custom blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 4)  # 3 categories + blank
        self.assertEqual(choices[0], ('', 'Choose one'))

    def test_radioselect_rendering(self):
        """
        Test that the RadioSelect widget renders without a checked blank option
        when the field is required and no value is selected.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True
        )

        # Render the widget with no value selected
        html = field.widget.render('category', None)

        # The HTML should not contain a blank option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should contain the three category options
        self.assertIn('First', html)
        self.assertIn('Second', html)
        self.assertIn('Third', html)

        # None of the options should be checked
        self.assertNotIn('checked', html)
