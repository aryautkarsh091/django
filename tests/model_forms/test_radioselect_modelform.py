"""
Test that RadioSelect widgets work properly with ModelForms and foreign keys.
This tests the exact scenario described in the issue.
"""
from django import forms
from django.test import TestCase

from .models import Article, Writer


class RadioSelectModelFormTests(TestCase):
    """Test RadioSelect with ModelForm foreign key fields."""

    @classmethod
    def setUpTestData(cls):
        cls.writer1 = Writer.objects.create(name='Writer One')
        cls.writer2 = Writer.objects.create(name='Writer Two')

    def test_modelform_foreignkey_radioselect_blank_false(self):
        """
        ModelForm with ForeignKey(blank=False) using RadioSelect should not
        show a blank option.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should not include blank option since writer is required
        self.assertEqual(len(choices), 2)
        # First choice should be a writer, not blank
        self.assertNotEqual(choices[0][0], '')
        self.assertIn('Writer', choices[0][1])

        # Check rendered HTML doesn't have a blank option checked
        html = form.as_p()
        self.assertNotIn('checked', html)  # No option should be pre-checked

    def test_modelform_foreignkey_radioselect_required_false(self):
        """
        ModelForm with required=False should show blank option with RadioSelect.
        Note: Setting required=False after instantiation doesn't affect empty_label.
        The field must be created with required=False.
        """
        class ArticleForm(forms.ModelForm):
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                required=False,
                widget=forms.RadioSelect()
            )

            class Meta:
                model = Article
                fields = ['writer']

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should include blank option since not required
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_modelform_foreignkey_with_instance_radioselect(self):
        """
        ModelForm with instance should have the instance value selected,
        not blank option.
        """
        article = Article.objects.create(
            headline='Test',
            slug='test',
            pub_date='2023-01-01',
            writer=self.writer1
        )

        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm(instance=article)
        choices = list(form.fields['writer'].choices)

        # Should not have blank option
        self.assertEqual(len(choices), 2)
        self.assertNotEqual(choices[0][0], '')

        # The instance's writer should be in the initial value
        self.assertEqual(form.initial['writer'], self.writer1.pk)

    def test_modelform_foreignkey_select_widget_has_blank(self):
        """
        ModelForm with Select widget should still show blank option
        (preserving existing behavior).
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                # Using default Select widget

        form = ArticleForm()
        choices = list(form.fields['writer'].choices)

        # Should include blank option with Select widget
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_modelform_radioselect_validation_required(self):
        """
        RadioSelect with required field should fail validation if not provided.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm(data={})
        self.assertFalse(form.is_valid())
        self.assertIn('writer', form.errors)

    def test_modelform_radioselect_validation_valid(self):
        """
        RadioSelect with valid selection should pass validation.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm(data={'writer': str(self.writer1.pk)})
        # Need other required fields for full validation
        form.fields['headline'] = forms.CharField()
        form.fields['slug'] = forms.SlugField()
        form.fields['pub_date'] = forms.DateField()

        # Just check that writer field validates correctly
        self.assertNotIn('writer', form.errors)
        writer = form.fields['writer'].clean(str(self.writer1.pk))
        self.assertEqual(writer, self.writer1)
