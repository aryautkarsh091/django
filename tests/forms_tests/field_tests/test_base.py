import copy

from django.forms import (
    CharField, ChoiceField, ComboField, Field, Form, MultiValueField, Select,
)
from django.test import SimpleTestCase


class BasicFieldsTests(SimpleTestCase):

    def test_field_sets_widget_is_required(self):
        self.assertTrue(Field(required=True).widget.is_required)
        self.assertFalse(Field(required=False).widget.is_required)

    def test_cooperative_multiple_inheritance(self):
        class A:
            def __init__(self):
                self.class_a_var = True
                super().__init__()

        class ComplexField(Field, A):
            def __init__(self):
                super().__init__()

        f = ComplexField()
        self.assertTrue(f.class_a_var)

    def test_field_deepcopies_widget_instance(self):
        class CustomChoiceField(ChoiceField):
            widget = Select(attrs={'class': 'my-custom-class'})

        class TestForm(Form):
            field1 = CustomChoiceField(choices=[])
            field2 = CustomChoiceField(choices=[])

        f = TestForm()
        f.fields['field1'].choices = [('1', '1')]
        f.fields['field2'].choices = [('2', '2')]
        self.assertEqual(f.fields['field1'].widget.choices, [('1', '1')])
        self.assertEqual(f.fields['field2'].widget.choices, [('2', '2')])

    def test_field_deepcopies_error_messages(self):
        """
        Test that __deepcopy__ creates independent copies of error_messages
        dictionary so that modifications to one field's error messages don't
        affect other copies of the field.
        """
        field = CharField(error_messages={'required': 'Custom required error'})
        field_copy = copy.deepcopy(field)

        # Verify the error_messages are equal but not the same object
        self.assertEqual(field.error_messages, field_copy.error_messages)
        self.assertIsNot(field.error_messages, field_copy.error_messages)

        # Modify the copy's error messages
        field_copy.error_messages['required'] = 'Modified error'

        # Original field's error messages should be unchanged
        self.assertEqual(field.error_messages['required'], 'Custom required error')
        self.assertEqual(field_copy.error_messages['required'], 'Modified error')

    def test_field_deepcopies_error_messages_in_form(self):
        """
        Test that when fields are deepcopied in Form.__init__, each form
        instance has independent error_messages that can be modified without
        affecting other instances.
        """
        class TestForm(Form):
            name = CharField()

        form1 = TestForm()
        form2 = TestForm()

        # Modify form1's field error messages
        form1.fields['name'].error_messages['required'] = 'Form1 custom error'

        # Verify form2's error messages are unchanged
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )
        self.assertEqual(
            form2.fields['name'].error_messages['required'],
            'This field is required.'
        )

    def test_field_deepcopies_error_messages_with_subclasses(self):
        """
        Test that subclasses of Field (ChoiceField, MultiValueField) that
        override __deepcopy__ still properly deep copy error_messages.
        """
        # Test ChoiceField
        choice_field = ChoiceField(
            choices=[('a', 'A'), ('b', 'B')],
            error_messages={'required': 'Custom choice error'}
        )
        choice_copy = copy.deepcopy(choice_field)

        self.assertEqual(choice_field.error_messages, choice_copy.error_messages)
        self.assertIsNot(choice_field.error_messages, choice_copy.error_messages)

        choice_copy.error_messages['required'] = 'Modified choice error'
        self.assertEqual(choice_field.error_messages['required'], 'Custom choice error')
        self.assertEqual(choice_copy.error_messages['required'], 'Modified choice error')

        # Test MultiValueField (ComboField is a concrete subclass)
        combo_field = ComboField(
            fields=[CharField(), CharField()],
            error_messages={'required': 'Custom combo error'}
        )
        combo_copy = copy.deepcopy(combo_field)

        self.assertEqual(combo_field.error_messages, combo_copy.error_messages)
        self.assertIsNot(combo_field.error_messages, combo_copy.error_messages)

        combo_copy.error_messages['required'] = 'Modified combo error'
        self.assertEqual(combo_field.error_messages['required'], 'Custom combo error')
        self.assertEqual(combo_copy.error_messages['required'], 'Modified combo error')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
