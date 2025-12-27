"""
Test for the specific example from the issue:
RadioSelect widget for foreign keys should not present a blank option if blank=False
"""
from django import forms
from django.db import models
from django.forms import ModelForm, RadioSelect
from django.test import TestCase


class BatchData(models.Model):
    """Test model for the example."""
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'model_forms'

    def __str__(self):
        return self.name


class TestRun(models.Model):
    """Test model for the example with blank=False foreign key."""
    data_file = models.ForeignKey(
        BatchData,
        on_delete=models.SET_NULL,
        null=True,
        blank=False
    )

    class Meta:
        app_label = 'model_forms'


class TestRunForm(ModelForm):
    """Form with RadioSelect widget for foreign key."""
    class Meta:
        model = TestRun
        fields = ['data_file']
        widgets = {'data_file': RadioSelect()}


class IssueExampleTest(TestCase):
    """Test the exact example from the issue."""

    def setUp(self):
        """Create test data."""
        self.data_file_1 = BatchData.objects.create(name='First Data File')
        self.data_file_2 = BatchData.objects.create(name='Second Data File')

    def test_radioselect_no_blank_option_with_blank_false(self):
        """
        RadioSelect widget for a ForeignKey with blank=False should not
        present a blank "--------" option.
        """
        form = TestRunForm()

        # The data_file field should use RadioSelect
        self.assertIsInstance(form.fields['data_file'].widget, RadioSelect)

        # The field should not have an empty_label
        self.assertIsNone(form.fields['data_file'].empty_label)

        # Check that rendered HTML doesn't have a checked blank option
        html = str(form['data_file'])

        # Should not contain the blank option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should contain the actual data files
        self.assertIn('First Data File', html)
        self.assertIn('Second Data File', html)

        # No option should be checked by default (no checked="checked")
        # Count the number of 'checked' attributes - should be 0
        self.assertEqual(html.count('checked'), 0)

    def test_radioselect_form_rendering(self):
        """
        Test that the form renders correctly without a checked blank option.
        """
        form = TestRunForm()

        # Get the rendered widget
        widget_html = form.fields['data_file'].widget.render(
            'data_file', None, attrs={'id': 'id_data_file'}
        )

        # Should have exactly 2 radio buttons (not 3 with a blank)
        self.assertEqual(widget_html.count('type="radio"'), 2)

        # Should not have a blank value option
        self.assertNotIn('value=""', widget_html)

        # Should not have a "--------" label
        self.assertNotIn('---------', widget_html)

        # Should have the data file options
        self.assertIn('First Data File', widget_html)
        self.assertIn('Second Data File', widget_html)
