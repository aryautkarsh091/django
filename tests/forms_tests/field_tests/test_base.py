import copy

from django.forms import ChoiceField, Field, Form, Select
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

    def test_field_deepcopies_error_messages_dict(self):
        """
        Test that __deepcopy__ creates a separate copy of the error_messages
        dictionary so that changes to one field's error messages don't affect
        other fields.
        """
        field1 = Field()
        field2 = copy.deepcopy(field1)

        # Modify field1's error_messages dictionary
        field1.error_messages['required'] = 'Custom required message'

        # field2 should still have the original error message
        self.assertNotEqual(field1.error_messages['required'], field2.error_messages['required'])

    def test_field_deepcopies_error_messages_in_form(self):
        """
        Test that each form instance has its own copy of field error messages.
        This simulates the issue described in the bug where form instances
        share error_messages dictionaries.
        """
        class TestForm(Form):
            name = Field()

        form1 = TestForm()
        form2 = TestForm()

        # Modify error messages on form1's field
        form1.fields['name'].error_messages['required'] = 'Form1 custom message'

        # form2's field should not be affected
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )

    def test_field_deepcopy_preserves_error_messages(self):
        """
        Test that deepcopy preserves custom error messages.
        """
        custom_messages = {
            'required': 'This is required',
            'invalid': 'This is invalid',
        }
        field1 = Field(error_messages=custom_messages)
        field2 = copy.deepcopy(field1)

        # Both fields should have the same error messages
        self.assertEqual(field1.error_messages['required'], field2.error_messages['required'])
        self.assertEqual(field1.error_messages['invalid'], field2.error_messages['invalid'])

        # But they should be independent dictionaries
        field1.error_messages['required'] = 'Modified message'
        self.assertNotEqual(field1.error_messages['required'], field2.error_messages['required'])


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
