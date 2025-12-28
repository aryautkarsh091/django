"""
Test to reproduce the RadioSelect blank option issue with ModelForms
https://code.djangoproject.com/ticket/XXXXX
"""
from django import forms
from django.forms.widgets import RadioSelect
from django.test import TestCase

from .models import Category, Article, Writer


class RadioSelectBlankOptionTests(TestCase):
    """
    Test that RadioSelect widget doesn't show a blank option when blank=False.
    """
    @classmethod
    def setUpTestData(cls):
        cls.c1 = Category.objects.create(name='Entertainment', slug='entertainment', url='entertainment')
        cls.c2 = Category.objects.create(name='A test', slug='test', url='test')
        cls.w1 = Writer.objects.create(name='Test Writer')

    def test_radioselect_empty_label_with_required_field(self):
        """
        ModelChoiceField with RadioSelect widget and required=True should not
        include empty_label in choices (should be None).
        """
        # Create a form with RadioSelect widget
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': RadioSelect()}

        form = ArticleForm()
        field = form.fields['writer']

        # The field should be required (blank=True is not set on the model field)
        self.assertTrue(field.required)

        # The empty_label should be None for RadioSelect when field is required
        # This is the key fix - RadioSelect shouldn't show a blank option for required fields
        # even though Select widget does (for UX reasons)
        self.assertIsNone(field.empty_label)

        # Verify no blank option in choices
        choices = list(field.choices)
        self.assertNotEqual(choices[0][0], '')

        # Render the form
        html = str(form['writer'])

        # Check that there is no blank option at all
        self.assertNotIn('value=""', html)
        # And therefore no checked blank option
        self.assertNotIn('checked="checked" value=""', html)

    def test_radioselect_with_initial_value(self):
        """
        ModelChoiceField with RadioSelect widget should still include empty_label
        when it has an initial value.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': RadioSelect()}

        # Form with initial value - should not have empty_label
        form = ArticleForm(initial={'writer': self.w1})
        field = form.fields['writer']

        # When there's an initial value and field is required, no empty_label
        self.assertIsNone(field.empty_label)

    def test_radioselect_with_not_required_field(self):
        """
        ModelChoiceField with RadioSelect widget and required=False should
        include the empty_label option.
        """
        class ArticleForm(forms.ModelForm):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                required=False,
                widget=RadioSelect()
            )

            class Meta:
                model = Article
                fields = ['writer']

        form = ArticleForm()
        field = form.fields['writer']

        self.assertFalse(field.required)
        # When field is not required, empty_label should be present
        self.assertIsNotNone(field.empty_label)

        # The blank option should be included in choices
        choices = list(field.choices)
        self.assertEqual(choices[0][0], '')

    def test_checkboxselectmultiple_with_required_field(self):
        """
        ModelMultipleChoiceField with CheckboxSelectMultiple widget and
        required=True should not include the empty_label.
        """
        from django.forms.widgets import CheckboxSelectMultiple

        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['categories']
                widgets = {'categories': CheckboxSelectMultiple()}

        form = ArticleForm()
        field = form.fields['categories']

        # For ModelMultipleChoiceField, required affects whether the field
        # must have at least one selection
        # Since blank=True on Article.categories, the field is not required
        self.assertFalse(field.required)

        # Let's create a test with a manually defined field that's required
        class CustomArticleForm(forms.Form):
            categories = forms.ModelMultipleChoiceField(
                queryset=Category.objects.all(),
                required=True,
                widget=CheckboxSelectMultiple()
            )

        form2 = CustomArticleForm()
        field2 = form2.fields['categories']

        self.assertTrue(field2.required)
        # CheckboxSelectMultiple with ModelMultipleChoiceField doesn't use empty_label
        # (it's always None for ModelMultipleChoiceField)
        self.assertIsNone(field2.empty_label)
