"""
Tests for RadioSelect widget with ModelChoiceField and blank=False foreign keys.
"""
from django import forms
from django.forms.widgets import RadioSelect
from django.test import TestCase

from .models import Article, Writer, Category


class RadioSelectBlankTests(TestCase):
    """
    Test that RadioSelect widget for foreign keys with blank=False
    should not present a blank option.
    """

    @classmethod
    def setUpTestData(cls):
        cls.writer1 = Writer.objects.create(name='Alice Author')
        cls.writer2 = Writer.objects.create(name='Bob Writer')
        cls.writer3 = Writer.objects.create(name='Charlie Creator')

    def test_radioselect_no_blank_option_for_required_field(self):
        """
        RadioSelect for a required ModelChoiceField should not include
        a blank option since RadioSelect has an inherent unfilled state.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=RadioSelect,
                required=True
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have a blank choice
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0][1], 'Alice Author')
        self.assertEqual(choices[1][1], 'Bob Writer')
        self.assertEqual(choices[2][1], 'Charlie Creator')

        # Verify no empty string choice
        for choice_value, choice_label in choices:
            self.assertNotEqual(choice_value, '')

    def test_radioselect_blank_option_for_optional_field(self):
        """
        RadioSelect for an optional ModelChoiceField should still include
        a blank option to allow explicit "no selection".
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=RadioSelect,
                required=False
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should have a blank choice at the beginning
        self.assertEqual(len(choices), 4)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_select_widget_keeps_blank_option_for_required_field(self):
        """
        Regular Select widget for a required ModelChoiceField should still
        include a blank option (existing behavior).
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                required=True
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should have a blank choice at the beginning (default Select behavior)
        self.assertEqual(len(choices), 4)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_modelform_with_radioselect_widget(self):
        """
        Test ModelForm with RadioSelect widget for a ForeignKey field
        with blank=False.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': RadioSelect()}

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have a blank choice since writer field has blank=False
        # (it's required by default)
        self.assertEqual(len(choices), 3)

        # Verify no empty string choice
        for choice_value, choice_label in choices:
            self.assertNotEqual(choice_value, '')

    def test_radioselect_with_initial_value(self):
        """
        RadioSelect with an initial value and required=True should not
        show blank option.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=RadioSelect,
                required=True,
                initial=self.writer1.pk
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have a blank choice even with initial value
        self.assertEqual(len(choices), 3)

        # Verify no empty string choice
        for choice_value, choice_label in choices:
            self.assertNotEqual(choice_value, '')

    def test_radioselect_render_no_checked_when_no_value(self):
        """
        RadioSelect should render with no checked option when there's no value,
        showing its inherent unfilled state.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=RadioSelect,
                required=True
            )

        form = ArticleForm()
        html = form.as_p()

        # Should not have checked="checked" attribute in any radio button
        self.assertNotIn('checked', html)

        # Should not have a "-------" or blank option
        self.assertNotIn('---------', html)

    def test_custom_empty_label_ignored_for_radioselect_required(self):
        """
        Custom empty_label should be ignored for RadioSelect with required=True.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=RadioSelect,
                required=True,
                empty_label="-- Choose a writer --"
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have a blank choice even with custom empty_label
        self.assertEqual(len(choices), 3)

        # Verify the custom empty label is not present
        for choice_value, choice_label in choices:
            self.assertNotEqual(choice_label, "-- Choose a writer --")

    def test_custom_empty_label_respected_for_radioselect_optional(self):
        """
        Custom empty_label should be respected for RadioSelect with required=False.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=RadioSelect,
                required=False,
                empty_label="-- Optional writer --"
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should have a blank choice with custom label
        self.assertEqual(len(choices), 4)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '-- Optional writer --')
