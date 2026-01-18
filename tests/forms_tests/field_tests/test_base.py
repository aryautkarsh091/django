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

    def test_field_deepcopy_error_messages(self):
        """
        Test that __deepcopy__ creates independent error_messages dictionaries.
        """
        field = Field(error_messages={'required': 'Custom required message'})
        field_copy = copy.deepcopy(field)

        # Verify they have the same initial content
        self.assertEqual(field.error_messages, field_copy.error_messages)

        # Verify they are different objects
        self.assertIsNot(field.error_messages, field_copy.error_messages)

        # Modify the copy's error_messages
        field_copy.error_messages['required'] = 'Modified message'

        # Verify the original is unchanged
        self.assertEqual(field.error_messages['required'], 'Custom required message')
        self.assertEqual(field_copy.error_messages['required'], 'Modified message')

    def test_field_deepcopy_error_messages_in_form(self):
        """
        Test that form instances have independent error_messages for fields.
        """
        class TestForm(Form):
            name = Field()

        form1 = TestForm()
        form2 = TestForm()

        # Verify error_messages are different objects
        self.assertIsNot(form1.fields['name'].error_messages, form2.fields['name'].error_messages)

        # Modify form1's field error message
        form1.fields['name'].error_messages['required'] = 'Form1 custom message'

        # Verify form2's error message is unchanged
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
