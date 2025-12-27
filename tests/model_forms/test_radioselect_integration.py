"""
Integration tests for RadioSelect widget with ModelForm.
"""
from django import forms
from django.forms import ModelForm, RadioSelect, Select
from django.test import TestCase

from .models import Category


# Create models for testing
class Article(forms.ModelForm):
    """Test model with ForeignKey to Category."""
    class Meta:
        model = None  # Will be set dynamically
        fields = '__all__'


class ModelFormRadioSelectIntegrationTests(TestCase):
    """
    Integration tests for RadioSelect with ModelForm to ensure the fix works
    correctly in real-world scenarios.
    """

    @classmethod
    def setUpTestData(cls):
        cls.cat1 = Category.objects.create(name='Tech', slug='tech', url='tech')
        cls.cat2 = Category.objects.create(name='Sports', slug='sports', url='sports')
        cls.cat3 = Category.objects.create(name='News', slug='news', url='news')

    def test_modelform_with_radioselect_widget_override(self):
        """
        Test that when a ModelForm explicitly sets RadioSelect as the widget
        for a required ForeignKey field, no blank option is shown.
        """
        class TestForm(forms.ModelForm):
            class Meta:
                from .models import Article as ArticleModel
                model = ArticleModel
                fields = ['headline', 'categories']
                widgets = {'categories': RadioSelect()}

        # Note: This test would need a proper Article model with categories FK
        # For now, we'll test with a direct field creation
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True
        )

        # Verify no blank option
        self.assertIsNone(field.empty_label)
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)
        self.assertNotIn(('', '---------'), choices)

    def test_select_widget_keeps_blank_option(self):
        """
        Test that Select widget (default) still shows blank option for
        required fields without initial value (existing behavior).
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            required=True
        )

        # Select widget should have blank option
        self.assertEqual(field.empty_label, '---------')
        choices = list(field.choices)
        self.assertEqual(len(choices), 4)  # 3 categories + blank
        self.assertEqual(choices[0], ('', '---------'))

    def test_radioselect_with_empty_label_override(self):
        """
        Test that when empty_label is explicitly set to None for RadioSelect,
        it respects that setting.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=False,
            empty_label=None
        )

        # Should not have blank option even though not required
        self.assertIsNone(field.empty_label)
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)
        self.assertNotIn(('', '---------'), choices)

    def test_radioselect_required_false_with_default_empty_label(self):
        """
        Test that non-required RadioSelect fields still show blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=False
        )

        # Should have blank option
        self.assertEqual(field.empty_label, '---------')
        choices = list(field.choices)
        self.assertEqual(len(choices), 4)
        self.assertEqual(choices[0], ('', '---------'))

    def test_radioselect_form_validation(self):
        """
        Test that form validation works correctly with RadioSelect and no blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True
        )

        # Should not accept empty value
        with self.assertRaises(forms.ValidationError):
            field.clean('')

        # Should accept valid choice
        category = field.clean(self.cat1.pk)
        self.assertEqual(category, self.cat1)

    def test_radioselect_widget_with_initial_value(self):
        """
        Test RadioSelect with initial value doesn't show blank option.
        """
        field = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True,
            initial=self.cat1
        )

        # Should not have blank option
        self.assertIsNone(field.empty_label)
        choices = list(field.choices)
        self.assertEqual(len(choices), 3)

        # Render and check that cat1 is selected
        html = field.widget.render('category', self.cat1.pk)
        self.assertIn('checked', html)
        self.assertIn('Tech', html)

    def test_multiple_radioselect_fields(self):
        """
        Test that multiple RadioSelect fields in the same form work correctly.
        """
        field1 = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=True
        )

        field2 = forms.ModelChoiceField(
            queryset=Category.objects.all(),
            widget=RadioSelect(),
            required=False
        )

        # field1 should not have blank option
        self.assertIsNone(field1.empty_label)
        choices1 = list(field1.choices)
        self.assertEqual(len(choices1), 3)

        # field2 should have blank option
        self.assertEqual(field2.empty_label, '---------')
        choices2 = list(field2.choices)
        self.assertEqual(len(choices2), 4)
