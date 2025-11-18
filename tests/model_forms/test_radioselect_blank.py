"""
Tests for RadioSelect widget behavior with blank/null on ForeignKey fields
"""
from django import forms
from django.forms.widgets import RadioSelect, Select
from django.test import TestCase

from .models import Category, Writer


class RadioSelectBlankOptionTests(TestCase):
    """Test that RadioSelect widgets don't show blank option when blank=False"""

    @classmethod
    def setUpTestData(cls):
        cls.c1 = Category.objects.create(name='Entertainment', slug='entertainment', url='entertainment')
        cls.c2 = Category.objects.create(name='A test', slug='test', url='test')
        cls.w1 = Writer.objects.create(name='John Doe')

    def test_radioselect_required_no_blank_option(self):
        """
        When a ModelChoiceField is required (blank=False) and uses RadioSelect widget,
        it should not include the empty '-------' option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True,
            widget=RadioSelect
        )

        # Check that empty_label is None for required RadioSelect
        self.assertIsNone(field.empty_label)

        # Check that choices don't include the blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 2)  # Only 2 categories, no blank option
        self.assertEqual(choices[0][0], self.c1.pk)
        self.assertEqual(choices[1][0], self.c2.pk)

    def test_radioselect_not_required_has_blank_option(self):
        """
        When a ModelChoiceField is not required (blank=True) and uses RadioSelect widget,
        it should include the empty '-------' option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=False,
            widget=RadioSelect
        )

        # Check that empty_label is set for non-required RadioSelect
        self.assertEqual(field.empty_label, '---------')

        # Check that choices include the blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # 2 categories + 1 blank option
        self.assertEqual(choices[0], ('', '---------'))
        self.assertEqual(choices[1][0], self.c1.pk)
        self.assertEqual(choices[2][0], self.c2.pk)

    def test_select_required_has_blank_option(self):
        """
        When a ModelChoiceField is required and uses Select widget (default),
        it should still include the empty '-------' option for idiomatic reasons.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True,
            widget=Select
        )

        # Select widget should have empty_label even when required
        self.assertEqual(field.empty_label, '---------')

        # Check that choices include the blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)  # 2 categories + 1 blank option
        self.assertEqual(choices[0], ('', '---------'))

    def test_radioselect_required_with_initial_no_blank_option(self):
        """
        When a ModelChoiceField is required with an initial value and uses RadioSelect,
        it should not include the blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True,
            initial=self.c1,
            widget=RadioSelect
        )

        # Check that empty_label is None
        self.assertIsNone(field.empty_label)

        # Check that choices don't include the blank option
        choices = list(field.choices)
        self.assertEqual(len(choices), 2)  # Only 2 categories, no blank option

    def test_radioselect_in_modelform_blank_false(self):
        """
        Test RadioSelect in a ModelForm where the ForeignKey has blank=False
        (using Writer model which has no blank= specified, so defaults to blank=False)
        """
        from django.db import models
        from django.forms import ModelForm

        # Use Article model which has a ForeignKey to Writer with blank=False (default)
        from .models import Article

        class ArticleForm(ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': RadioSelect}

        form = ArticleForm()

        # The writer field should be required and not have blank option
        self.assertTrue(form.fields['writer'].required)
        self.assertIsNone(form.fields['writer'].empty_label)

        # Check rendered HTML doesn't have blank option
        html = str(form['writer'])
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

    def test_radioselect_rendering_no_checked_initial(self):
        """
        Test that RadioSelect renders without any checked option initially
        when blank=False and no initial value is provided.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True,
            widget=RadioSelect
        )

        # Render the field with no initial value
        html = field.widget.render('category', None, attrs={'id': 'id_category'})

        # Check that no input is checked
        self.assertNotIn('checked', html)

        # Check that blank option is not present
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)
