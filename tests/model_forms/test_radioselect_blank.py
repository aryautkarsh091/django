"""
Test for RadioSelect widget not showing blank option when blank=False.
"""
from django import forms
from django.test import TestCase

from .models import Article, Writer


class RadioSelectBlankTests(TestCase):
    """
    Tests for RadioSelect widget behavior with blank=False on ForeignKey fields.
    """
    @classmethod
    def setUpTestData(cls):
        cls.writer1 = Writer.objects.create(name='Writer 1')
        cls.writer2 = Writer.objects.create(name='Writer 2')
        cls.writer3 = Writer.objects.create(name='Writer 3')

    def test_radioselect_required_no_blank_option(self):
        """
        RadioSelect widget should not show blank option for required fields
        (blank=False).
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have empty choice
        self.assertEqual(len(choices), 3)
        self.assertNotIn(('', '---------'), choices)

        # Verify all writers are present
        choice_values = [choice[0].value if hasattr(choice[0], 'value') else choice[0] for choice in choices]
        self.assertIn(self.writer1.pk, choice_values)
        self.assertIn(self.writer2.pk, choice_values)
        self.assertIn(self.writer3.pk, choice_values)

    def test_radioselect_not_required_has_blank_option(self):
        """
        RadioSelect widget should show blank option when field is not required.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=forms.RadioSelect(),
                required=False
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should have empty choice
        self.assertEqual(len(choices), 4)
        self.assertEqual(choices[0], ('', '---------'))

    def test_radioselect_required_with_initial_no_blank_option(self):
        """
        RadioSelect widget should not show blank option for required fields
        even when initial value is set.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=forms.RadioSelect(),
                required=True,
                initial=self.writer1.pk
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have empty choice even with initial value
        self.assertEqual(len(choices), 3)
        self.assertNotIn(('', '---------'), choices)

    def test_select_widget_required_has_blank_option(self):
        """
        Select widget should still show blank option for required fields
        (existing behavior should be preserved).
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                # Default widget is Select

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Select widget should have empty choice even when required
        self.assertEqual(len(choices), 4)
        self.assertEqual(choices[0], ('', '---------'))

    def test_radioselect_render_no_checked_when_no_initial(self):
        """
        RadioSelect should not have any option checked when rendering a new form
        with no initial value.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm()
        html = form.as_p()

        # No radio button should be checked
        self.assertNotIn('checked', html)
        # Should not have the blank option in HTML
        self.assertNotIn('---------', html)

    def test_radioselect_custom_empty_label(self):
        """
        RadioSelect with required field should not show custom empty_label.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=forms.RadioSelect(),
                required=True,
                empty_label="Choose a writer"
            )

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not have custom empty label
        self.assertEqual(len(choices), 3)
        self.assertNotIn(('', 'Choose a writer'), choices)

    def test_modelchoicefield_len_radioselect_required(self):
        """
        Test that len() on choices returns correct count for RadioSelect with
        required field.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=forms.RadioSelect(),
                required=True
            )

        form = ArticleForm()
        # Should be 3 (no empty option)
        self.assertEqual(len(form.fields['writer'].choices), 3)

    def test_modelchoicefield_bool_radioselect_required(self):
        """
        Test that bool() on choices works correctly for RadioSelect with
        required field.
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                widget=forms.RadioSelect(),
                required=True
            )

        form = ArticleForm()
        # Should be True because there are choices
        self.assertTrue(form.fields['writer'].choices)

    def test_modelchoicefield_bool_radioselect_required_empty_queryset(self):
        """
        Test that bool() on choices returns True even with empty queryset when
        RadioSelect is required (no empty label to show).
        """
        class ArticleForm(forms.Form):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.none(),
                widget=forms.RadioSelect(),
                required=True
            )

        form = ArticleForm()
        # Should be False because there are no choices and no empty option
        self.assertFalse(form.fields['writer'].choices)
