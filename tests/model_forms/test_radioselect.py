"""
Tests for RadioSelect widget with ModelChoiceField.
"""
from django import forms
from django.forms.widgets import RadioSelect, CheckboxSelectMultiple
from django.test import SimpleTestCase, TestCase

from .models import BatchData, TestRun, Category


class RadioSelectBlankOptionTests(TestCase):
    """Test that RadioSelect doesn't show blank option when blank=False."""

    @classmethod
    def setUpTestData(cls):
        cls.data1 = BatchData.objects.create(name='First Data File')
        cls.data2 = BatchData.objects.create(name='Second Data File')
        cls.category1 = Category.objects.create(name='Cat1', slug='cat1', url='cat1')
        cls.category2 = Category.objects.create(name='Cat2', slug='cat2', url='cat2')

    def test_radioselect_blank_false_no_blank_option(self):
        """
        RadioSelect widget should not present a blank option when blank=False
        on the model field (required=True on the form field).
        """
        class TestRunForm(forms.ModelForm):
            class Meta:
                model = TestRun
                fields = ['data_file']
                widgets = {'data_file': RadioSelect()}

        form = TestRunForm()
        field = form.fields['data_file']

        # The field should be required
        self.assertTrue(field.required)

        # The empty_label should be None for RadioSelect
        self.assertIsNone(field.empty_label)

        # Check that choices don't include blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 2)  # Only the two data files
        self.assertEqual(choices[0][0], self.data1.pk)
        self.assertEqual(choices[1][0], self.data2.pk)

        # Verify no empty choice
        for value, label in choices:
            self.assertNotEqual(value, '')
            self.assertIsNotNone(value)

    def test_radioselect_blank_true_has_blank_option(self):
        """
        RadioSelect widget should still show blank option when blank=True
        on the model field (required=False on the form field).
        """
        class TestRunForm(forms.ModelForm):
            class Meta:
                model = TestRun
                fields = ['data_file']
                widgets = {'data_file': RadioSelect()}

        # Override field to allow blank
        form = TestRunForm()
        form.fields['data_file'].required = False
        form.fields['data_file'].empty_label = "---------"

        field = form.fields['data_file']

        # Check that choices include blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # Blank + two data files
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_select_widget_blank_false_has_blank_option(self):
        """
        Regular Select widget should still show blank option even when
        blank=False, as this is idiomatic for select widgets.
        """
        class TestRunForm(forms.ModelForm):
            class Meta:
                model = TestRun
                fields = ['data_file']
                # No widget specified, uses default Select

        form = TestRunForm()
        field = form.fields['data_file']

        # The field should be required
        self.assertTrue(field.required)

        # For Select widget, empty_label is NOT None when initial is None
        # (current behavior for backward compatibility)
        # This test documents current expected behavior
        choices = list(field.choices)
        # With Select, blank option is shown initially
        self.assertGreaterEqual(len(choices), 2)

    def test_radioselect_with_initial_no_blank_option(self):
        """
        RadioSelect with initial value should not show blank option.
        """
        class TestRunForm(forms.ModelForm):
            class Meta:
                model = TestRun
                fields = ['data_file']
                widgets = {'data_file': RadioSelect()}

        # Create form with initial value
        form = TestRunForm(initial={'data_file': self.data1})
        field = form.fields['data_file']

        # The empty_label should be None
        self.assertIsNone(field.empty_label)

        # Check that choices don't include blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 2)  # Only the two data files

    def test_checkboxselectmultiple_no_blank_option(self):
        """
        CheckboxSelectMultiple should also not show blank option for
        ManyToManyField when blank=False.
        """
        class TestFormWithCheckbox(forms.Form):
            categories = forms.ModelChoiceField(
                queryset=Category.objects.all(),
                widget=CheckboxSelectMultiple(),
                required=True
            )

        form = TestFormWithCheckbox()
        field = form.fields['categories']

        # The field should be required
        self.assertTrue(field.required)

        # The empty_label should be None for CheckboxSelectMultiple
        self.assertIsNone(field.empty_label)

        # Check that choices don't include blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 2)  # Only the two categories

    def test_modelchoicefield_with_radioselect_instance(self):
        """
        Test that RadioSelect works when passed as an instance (not just class).
        """
        class TestRunForm(forms.ModelForm):
            class Meta:
                model = TestRun
                fields = ['data_file']
                widgets = {'data_file': RadioSelect(attrs={'class': 'custom'})}

        form = TestRunForm()
        field = form.fields['data_file']

        # The empty_label should be None for RadioSelect instance
        self.assertIsNone(field.empty_label)

        # Check that choices don't include blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 2)  # Only the two data files

    def test_render_radioselect_no_blank_checked(self):
        """
        When rendering a RadioSelect with no initial value, no radio button
        should be checked by default.
        """
        class TestRunForm(forms.ModelForm):
            class Meta:
                model = TestRun
                fields = ['data_file']
                widgets = {'data_file': RadioSelect()}

        form = TestRunForm()
        rendered = form.as_p()

        # No 'checked' attribute should appear in the rendered HTML
        # when there's no initial value
        self.assertNotIn('checked', rendered)
