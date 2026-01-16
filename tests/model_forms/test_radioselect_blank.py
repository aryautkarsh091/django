"""
Tests for ModelForm RadioSelect widget with blank=False foreign keys.
"""
from django import forms
from django.forms import ModelForm, RadioSelect
from django.test import TestCase

from .models import Award, Character, Writer


class RadioSelectBlankTests(TestCase):
    """Tests for RadioSelect widget on foreign keys with blank=False."""

    @classmethod
    def setUpTestData(cls):
        cls.writer1 = Writer.objects.create(name='Writer 1')
        cls.writer2 = Writer.objects.create(name='Writer 2')
        cls.character1 = Character.objects.create(
            username='char1',
            last_action='2023-01-01 00:00:00'
        )
        cls.character2 = Character.objects.create(
            username='char2',
            last_action='2023-01-02 00:00:00'
        )

    def test_radioselect_blank_false_no_empty_option(self):
        """
        RadioSelect widget for a ForeignKey with blank=False should not
        include an empty option in choices.
        """
        class AwardForm(ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                widgets = {'character': RadioSelect()}

        form = AwardForm()
        # Check that the choices don't include an empty option
        choices = list(form.fields['character'].choices)
        # Should only have the two character options, no empty option
        self.assertEqual(len(choices), 2)
        # Verify empty label is not present
        self.assertIsNone(form.fields['character'].empty_label)
        # Check that none of the choices have an empty value
        for choice_value, choice_label in choices:
            self.assertNotEqual(choice_value, '')

    def test_radioselect_blank_false_rendered_html(self):
        """
        RadioSelect widget for a ForeignKey with blank=False should not
        render a blank radio option in the HTML output.
        """
        class AwardForm(ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                widgets = {'character': RadioSelect()}

        form = AwardForm()
        html = str(form['character'])
        # Should not contain a "-------" option or empty value
        self.assertNotIn('---------', html)
        self.assertNotIn('value=""', html)
        # Should contain the actual character values (as the Character model renders as "Character object (X)")
        self.assertIn(f'value="{self.character1.pk}"', html)
        self.assertIn(f'value="{self.character2.pk}"', html)

    def test_radioselect_blank_true_has_empty_option(self):
        """
        RadioSelect widget for a ForeignKey with blank=True should still
        include an empty option (existing behavior).
        """
        class WriterAwardForm(forms.Form):
            # Using a form field directly to control blank=True behavior
            writer = forms.ModelChoiceField(
                queryset=Writer.objects.all(),
                required=False,
                widget=RadioSelect()
            )

        form = WriterAwardForm()
        choices = list(form.fields['writer'].choices)
        # Should have the empty option plus the two writers
        self.assertEqual(len(choices), 3)
        # The first choice should be the empty one
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_radioselect_with_instance_no_empty_option(self):
        """
        RadioSelect widget for a ForeignKey with blank=False should not
        include an empty option even when editing an existing instance.
        """
        award = Award.objects.create(name='Best Actor', character=self.character1)

        class AwardForm(ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                widgets = {'character': RadioSelect()}

        form = AwardForm(instance=award)
        choices = list(form.fields['character'].choices)
        # Should only have the two character options, no empty option
        self.assertEqual(len(choices), 2)
        # Verify empty label is not present
        self.assertIsNone(form.fields['character'].empty_label)

    def test_radioselect_required_field_no_empty_option(self):
        """
        RadioSelect widget for a required ModelChoiceField should not
        include an empty option.
        """
        class CharacterForm(forms.Form):
            character = forms.ModelChoiceField(
                queryset=Character.objects.all(),
                required=True,
                widget=RadioSelect()
            )

        form = CharacterForm()
        choices = list(form.fields['character'].choices)
        # Should only have the two character options, no empty option
        self.assertEqual(len(choices), 2)
        # Verify empty label is not present
        self.assertIsNone(form.fields['character'].empty_label)

    def test_select_widget_blank_false_has_empty_option(self):
        """
        Regular Select widget should still include an empty option for
        a ForeignKey with blank=False (existing behavior).
        """
        class AwardForm(ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                # Using default Select widget (not RadioSelect)

        form = AwardForm()
        choices = list(form.fields['character'].choices)
        # Should have the empty option plus the two characters
        self.assertEqual(len(choices), 3)
        # The first choice should be the empty one
        self.assertEqual(choices[0][0], '')
        self.assertEqual(choices[0][1], '---------')

    def test_radioselect_widget_class_no_empty_option(self):
        """
        RadioSelect widget passed as a class (not instance) should also
        suppress empty options for required fields.
        """
        class AwardForm(ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                widgets = {'character': RadioSelect}  # Pass class, not instance

        form = AwardForm()
        choices = list(form.fields['character'].choices)
        # Should only have the two character options, no empty option
        self.assertEqual(len(choices), 2)
        # Verify empty label is not present
        self.assertIsNone(form.fields['character'].empty_label)

    def test_radioselect_with_initial_no_empty_option(self):
        """
        RadioSelect widget with initial value and blank=False should not
        include an empty option.
        """
        class CharacterForm(forms.Form):
            character = forms.ModelChoiceField(
                queryset=Character.objects.all(),
                required=True,
                widget=RadioSelect(),
                initial=self.character1
            )

        form = CharacterForm()
        choices = list(form.fields['character'].choices)
        # Should only have the two character options, no empty option
        self.assertEqual(len(choices), 2)
        # Verify empty label is not present
        self.assertIsNone(form.fields['character'].empty_label)

    def test_radioselect_validation_no_blank_selected(self):
        """
        RadioSelect widget should properly validate when no option is selected
        and blank=False.
        """
        class AwardForm(ModelForm):
            class Meta:
                model = Award
                fields = ['name', 'character']
                widgets = {'character': RadioSelect()}

        # Submit form without selecting a character
        form = AwardForm(data={'name': 'Test Award'})
        self.assertFalse(form.is_valid())
        self.assertIn('character', form.errors)

        # Submit form with a character selected
        form = AwardForm(data={'name': 'Test Award', 'character': self.character1.pk})
        self.assertTrue(form.is_valid())
