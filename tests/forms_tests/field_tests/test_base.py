import copy

from django.forms import CharField, ChoiceField, Field, Form, Select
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

    def test_field_deepcopy_copies_error_messages(self):
        """
        Test that __deepcopy__ creates a deep copy of error_messages dict.
        Previously, error_messages was not deep copied, causing all copies
        to share the same dictionary.
        """
        # Test direct field deepcopy
        field1 = CharField(required=True)
        field2 = copy.deepcopy(field1)

        # error_messages dicts should be different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modifying field2's error message should not affect field1
        field2.error_messages['required'] = 'Custom error for field2'
        self.assertNotEqual(
            field1.error_messages['required'],
            field2.error_messages['required']
        )

    def test_form_field_error_messages_not_shared(self):
        """
        Test that form instances don't share error_messages between their fields.
        When a Form is instantiated, it deepcopies base_fields, so each form
        instance should have its own error_messages dictionaries.
        """
        class TestForm(Form):
            name = CharField(required=True)

        form1 = TestForm()
        form2 = TestForm()

        # error_messages dicts should be different objects
        self.assertIsNot(
            form1.fields['name'].error_messages,
            form2.fields['name'].error_messages
        )

        # Modifying form2's field error message should not affect form1
        original_error = str(form1.fields['name'].error_messages['required'])
        form2.fields['name'].error_messages['required'] = 'Custom error for form2'
        self.assertEqual(
            str(form1.fields['name'].error_messages['required']),
            original_error
        )
        self.assertEqual(
            form2.fields['name'].error_messages['required'],
            'Custom error for form2'
        )

    def test_field_deepcopy_with_mutable_error_message_values(self):
        """
        Test that __deepcopy__ creates a deep copy of error_messages dict,
        including any mutable values within the dict (edge case).
        """
        # Create a field with mutable values in error_messages
        field1 = CharField(
            required=True,
            error_messages={'custom': ['error1', 'error2']}
        )
        field2 = copy.deepcopy(field1)

        # error_messages dicts should be different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Mutable values should also be different objects
        self.assertIsNot(
            field1.error_messages['custom'],
            field2.error_messages['custom']
        )

        # Modifying field2's mutable value should not affect field1
        field2.error_messages['custom'].append('error3')
        self.assertEqual(field1.error_messages['custom'], ['error1', 'error2'])
        self.assertEqual(field2.error_messages['custom'], ['error1', 'error2', 'error3'])


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
