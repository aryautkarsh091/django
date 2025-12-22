"""
Test RadioSelect widget with ModelForm to ensure blank option is not shown
when blank=False on the model field.
"""
from django import forms
from django.test import SimpleTestCase, TestCase
from django.forms.widgets import RadioSelect, Select

from .models import Award, Character


class RadioSelectBlankOptionTests(TestCase):
    """Test RadioSelect widget behavior with blank=False foreign keys."""

    @classmethod
    def setUpTestData(cls):
        cls.char1 = Character.objects.create(
            username='user1',
            last_action='2024-01-01 12:00:00'
        )
        cls.char2 = Character.objects.create(
            username='user2',
            last_action='2024-01-02 12:00:00'
        )

    def test_radioselect_no_blank_option_when_blank_false(self):
        """
        RadioSelect widget should not present a blank option when the
        ForeignKey field has blank=False.
        """
        class AwardForm(forms.ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                widgets = {'character': RadioSelect()}

        form = AwardForm()

        # Check that empty_label is None for RadioSelect when field is required
        self.assertIsNone(
            form.fields['character'].empty_label,
            "empty_label should be None for required field with RadioSelect"
        )

        # Verify the HTML doesn't contain blank option
        html = str(form['character'])
        self.assertNotIn('value=""', html,
                         "RadioSelect should not have a blank option when blank=False")
        self.assertNotIn('---------', html,
                         "RadioSelect should not show '-------' when blank=False")

        # Verify that actual choices are present
        self.assertIn(f'value="{self.char1.pk}"', html)
        self.assertIn(f'value="{self.char2.pk}"', html)

    def test_select_has_blank_option_when_blank_false(self):
        """
        Select widget (default) should present a blank option even when
        the field has blank=False (this is the expected behavior for Select).
        """
        class AwardFormWithSelect(forms.ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                # Using default Select widget

        form = AwardFormWithSelect()
        html = str(form['character'])

        # For Select widget, blank option is OK even for required fields
        self.assertIn('value=""', html)
        self.assertIn('---------', html)

    def test_radioselect_with_initial_no_blank_option(self):
        """
        RadioSelect should not have blank option even when initial value is set.
        """
        class AwardForm(forms.ModelForm):
            class Meta:
                model = Award
                fields = ['character']
                widgets = {'character': RadioSelect()}

        form = AwardForm(initial={'character': self.char1})

        # Even with initial value, empty_label should be None for RadioSelect
        self.assertIsNone(form.fields['character'].empty_label)

        html = str(form['character'])
        self.assertNotIn('value=""', html)
        self.assertNotIn('---------', html)

        # Initial value should be marked as checked
        self.assertIn('checked', html)


class RadioSelectWithOptionalFieldTests(TestCase):
    """Test RadioSelect with optional foreign keys (blank=True)."""

    @classmethod
    def setUpTestData(cls):
        cls.char1 = Character.objects.create(
            username='user1',
            last_action='2024-01-01 12:00:00'
        )

    def test_radioselect_has_blank_option_when_blank_true(self):
        """
        RadioSelect widget should present a blank option when the
        ForeignKey field has blank=True.
        """
        from .models import Book, Writer

        # Book.author is ForeignKey with blank=True, null=True
        class BookForm(forms.ModelForm):
            class Meta:
                model = Book
                fields = ['author']
                widgets = {'author': RadioSelect()}

        form = BookForm()

        # For optional fields, empty_label should be present
        self.assertEqual(
            form.fields['author'].empty_label,
            '---------',
            "empty_label should be '---------' for optional field with RadioSelect"
        )

        html = str(form['author'])
        self.assertIn('value=""', html,
                      "RadioSelect should have a blank option when blank=True")
