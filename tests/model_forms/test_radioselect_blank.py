"""
Test for RadioSelect widget with foreign keys that have blank=False.
"""
from django import forms
from django.db import models
from django.forms.widgets import RadioSelect
from django.test import TestCase


# Test models
class BatchData(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'model_forms'

    def __str__(self):
        return self.name


class TestRun(models.Model):
    # Foreign key with blank=False should not show blank option with RadioSelect
    data_file = models.ForeignKey(BatchData, on_delete=models.SET_NULL, null=True, blank=False)

    class Meta:
        app_label = 'model_forms'


class TestRunForm(forms.ModelForm):
    class Meta:
        model = TestRun
        fields = ['data_file']
        widgets = {'data_file': RadioSelect()}


class RadioSelectBlankTests(TestCase):
    """Test that RadioSelect doesn't show blank option when blank=False."""

    @classmethod
    def setUpTestData(cls):
        cls.data1 = BatchData.objects.create(name='First Data File')
        cls.data2 = BatchData.objects.create(name='Second Data File')

    def test_radioselect_no_blank_option_when_blank_false(self):
        """
        RadioSelect widget should not present a blank option if blank=False on the model,
        even for a new form (without instance).
        """
        form = TestRunForm()
        html = form.as_p()

        # Should NOT contain a blank option (value="")
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should contain the actual choices
        self.assertIn('First Data File', html)
        self.assertIn('Second Data File', html)

        # No radio button should be checked by default
        self.assertNotIn('checked', html)

    def test_radioselect_with_initial_value(self):
        """
        RadioSelect with an initial value should have that option checked.
        """
        form = TestRunForm(initial={'data_file': self.data1})
        html = form.as_p()

        # Should NOT contain a blank option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should have exactly one checked option
        self.assertEqual(html.count('checked'), 1)

    def test_radioselect_with_instance(self):
        """
        RadioSelect with an instance should have the instance's value checked.
        """
        test_run = TestRun.objects.create(data_file=self.data2)
        form = TestRunForm(instance=test_run)
        html = form.as_p()

        # Should NOT contain a blank option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should have exactly one checked option
        self.assertEqual(html.count('checked'), 1)

    def test_radioselect_choices_count(self):
        """
        RadioSelect choices should not include the blank option when blank=False.
        """
        form = TestRunForm()
        field = form.fields['data_file']
        choices_list = list(field.choices)

        # Should have exactly 2 choices (not 3 with blank)
        self.assertEqual(len(choices_list), 2)

        # First choice should not be blank
        first_choice_value, first_choice_label = choices_list[0]
        self.assertNotEqual(first_choice_value, '')
        self.assertNotEqual(first_choice_label, '---------')


class TestRunOptionalForm(forms.ModelForm):
    """Form where the field allows blank (blank=True)."""
    class Meta:
        model = TestRun
        fields = ['data_file']
        widgets = {'data_file': RadioSelect()}


class TestRunOptional(models.Model):
    """Model with blank=True foreign key."""
    data_file = models.ForeignKey(BatchData, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        app_label = 'model_forms'


class TestRunOptionalForm(forms.ModelForm):
    class Meta:
        model = TestRunOptional
        fields = ['data_file']
        widgets = {'data_file': RadioSelect()}


class RadioSelectBlankTrueTests(TestCase):
    """Test that RadioSelect DOES show blank option when blank=True."""

    @classmethod
    def setUpTestData(cls):
        cls.data1 = BatchData.objects.create(name='First Data File')

    def test_radioselect_has_blank_option_when_blank_true(self):
        """
        RadioSelect widget SHOULD present a blank option if blank=True on the model.
        """
        form = TestRunOptionalForm()
        html = form.as_p()

        # SHOULD contain a blank option (value="")
        self.assertIn('value=""', html)
        self.assertIn('---------', html)

        # Should contain the actual choice
        self.assertIn('First Data File', html)

    def test_radioselect_blank_option_count(self):
        """
        RadioSelect choices should include the blank option when blank=True.
        """
        form = TestRunOptionalForm()
        field = form.fields['data_file']
        choices_list = list(field.choices)

        # Should have 2 choices (1 blank + 1 data file)
        self.assertEqual(len(choices_list), 2)

        # First choice should be blank
        first_choice_value, first_choice_label = choices_list[0]
        self.assertEqual(first_choice_value, '')
        self.assertEqual(first_choice_label, '---------')
