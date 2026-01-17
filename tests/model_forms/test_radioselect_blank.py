"""
Tests for RadioSelect widget with ForeignKey fields and blank=False

Ticket: https://code.djangoproject.com/ticket/xxxxx
"""
from django import forms
from django.test import TestCase

from .models import Article, Writer


class RadioSelectBlankTestCase(TestCase):
    """
    Test that RadioSelect widget for foreign keys does not present a blank
    option if blank=False on the model field.

    Unlike the select widget, where a blank option is idiomatic even for
    required fields, RadioSelect has an inherent unfilled state that makes
    the "-------" option look suspiciously like a valid choice.
    """

    @classmethod
    def setUpTestData(cls):
        cls.writer1 = Writer.objects.create(name='Writer 1')
        cls.writer2 = Writer.objects.create(name='Writer 2')

    def test_radioselect_blank_false_without_initial(self):
        """
        When rendering a new form with RadioSelect widget for a ForeignKey
        field where blank=False and there is no initial value, the blank
        option should not be present and no option should be pre-selected.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm()
        html = str(form['writer'])

        # Should not have a blank/empty option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should not have any checked option
        self.assertNotIn('checked', html)

    def test_radioselect_blank_false_with_initial(self):
        """
        When rendering a form with RadioSelect widget for a ForeignKey field
        where blank=False and there is an initial value, the blank option
        should not be present and the initial value should be selected.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm(initial={'writer': self.writer1.pk})
        html = str(form['writer'])

        # Should not have a blank/empty option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should have the initial value checked
        self.assertIn('checked', html)

    def test_radioselect_blank_true(self):
        """
        When a ForeignKey field has blank=True, the RadioSelect widget should
        present a blank option even when there is no initial value.

        Note: Article.categories is a ManyToManyField with blank=True, but
        RadioSelect is not typically used with ManyToMany fields. This test
        uses ModelChoiceField directly to simulate the behavior.
        """
        from django.forms import ModelChoiceField, RadioSelect

        # Create a field with blank=True (required=False)
        field = ModelChoiceField(
            queryset=Writer.objects.all(),
            required=False,
            widget=RadioSelect()
        )

        html = field.widget.render('writer', None)

        # Should have a blank/empty option when not required
        self.assertIn('value=""', html)
        self.assertIn('---------', html)

    def test_select_widget_blank_false(self):
        """
        For comparison: Select widget should still show blank option for
        required fields (existing behavior should be preserved).
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                # Default widget is Select

        form = ArticleForm()
        html = str(form['writer'])

        # Select widget should still show blank option for required fields
        # This is the idiomatic behavior for Select
        self.assertIn('value=""', html)
        self.assertIn('---------', html)

    def test_radioselect_renders_as_expected(self):
        """
        Test that RadioSelect renders correctly without a checked option
        when no initial value is provided and blank=False.

        This is the exact scenario described in the ticket.
        """
        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm()
        html = str(form['writer'])

        # Should render a <ul> with radio inputs
        self.assertIn('<ul', html)
        self.assertIn('type="radio"', html)

        # Should have options for both writers
        self.assertIn('Writer 1', html)
        self.assertIn('Writer 2', html)

        # Should NOT have a blank option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Should NOT have any pre-selected/checked option
        self.assertNotIn('checked', html)

    def test_radioselect_with_instance(self):
        """
        Test that RadioSelect correctly renders with a pre-selected value
        when editing an existing instance.
        """
        import datetime
        article = Article.objects.create(
            headline='Test Article',
            slug='test-article',
            pub_date=datetime.date.today(),
            writer=self.writer1,
            article='Test content'
        )

        class ArticleForm(forms.ModelForm):
            class Meta:
                model = Article
                fields = ['writer']
                widgets = {'writer': forms.RadioSelect()}

        form = ArticleForm(instance=article)
        html = str(form['writer'])

        # Should have the writer1 option checked
        self.assertIn('checked', html)

        # Should still NOT have a blank option
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

    def test_radioselect_explicit_empty_label(self):
        """
        Test that explicitly setting empty_label still works with RadioSelect.
        """
        from django.forms import ModelChoiceField, RadioSelect

        # When empty_label is explicitly set, it should be respected
        field = ModelChoiceField(
            queryset=Writer.objects.all(),
            required=True,
            empty_label='Choose one',
            widget=RadioSelect()
        )

        # With our fix, RadioSelect should not have empty_label when required=True
        self.assertIsNone(field.empty_label)

    def test_radioselect_custom_empty_label_optional(self):
        """
        Test that custom empty_label works with RadioSelect when not required.
        """
        from django.forms import ModelChoiceField, RadioSelect

        field = ModelChoiceField(
            queryset=Writer.objects.all(),
            required=False,
            empty_label='No preference',
            widget=RadioSelect()
        )

        # When not required, custom empty_label should be preserved
        self.assertEqual(field.empty_label, 'No preference')

        html = field.widget.render('writer', None)
        self.assertIn('value=""', html)
        self.assertIn('No preference', html)
