import copy
from django.forms import CharField, IntegerField, Form
from django.test import SimpleTestCase


class FieldDeepCopyTestCase(SimpleTestCase):
    """Tests for Field.__deepcopy__() to ensure error_messages are properly deep copied."""

    def test_field_deepcopy_error_messages_independence(self):
        """
        Test that deepcopy creates independent error_messages dictionaries.
        Modifying error_messages on a copied field should not affect the original.
        """
        # Create a field with custom error messages
        field1 = CharField(error_messages={'required': 'This is required'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Modify the error message in the copy
        field2.error_messages['required'] = 'Modified message'

        # The original field's error_messages should not be affected
        self.assertEqual(field1.error_messages['required'], 'This is required')
        self.assertEqual(field2.error_messages['required'], 'Modified message')

    def test_field_deepcopy_nested_error_messages(self):
        """
        Test that nested mutable values in error_messages are properly deep copied.
        """
        # Create a field with nested mutable error messages
        field1 = CharField()
        field1.error_messages['custom'] = {'nested': 'value'}

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Modify the nested value in the copy
        field2.error_messages['custom']['nested'] = 'modified'

        # The original field's nested error_messages should not be affected
        self.assertEqual(field1.error_messages['custom']['nested'], 'value')
        self.assertEqual(field2.error_messages['custom']['nested'], 'modified')

    def test_form_field_copy_error_messages_independence(self):
        """
        Test that form instances have independent field error_messages.
        This tests the real-world scenario described in the bug report.
        """
        class MyForm(Form):
            name = CharField()

        # Create two form instances
        form1 = MyForm()
        form2 = MyForm()

        # Modify error_messages on form1's field
        form1.fields['name'].error_messages['required'] = 'Form1 custom message'

        # form2's field should still have the default message
        self.assertNotEqual(
            form2.fields['name'].error_messages['required'],
            'Form1 custom message'
        )

    def test_field_deepcopy_with_multiple_error_messages(self):
        """
        Test that all error messages are properly deep copied.
        """
        field1 = IntegerField(
            min_value=5,
            max_value=10,
            error_messages={
                'required': 'Required message',
                'invalid': 'Invalid message',
                'min_value': 'Min value message',
                'max_value': 'Max value message',
            }
        )

        field2 = copy.deepcopy(field1)

        # Modify all error messages in the copy
        field2.error_messages['required'] = 'Modified required'
        field2.error_messages['invalid'] = 'Modified invalid'
        field2.error_messages['min_value'] = 'Modified min'
        field2.error_messages['max_value'] = 'Modified max'

        # Original should remain unchanged
        self.assertEqual(field1.error_messages['required'], 'Required message')
        self.assertEqual(field1.error_messages['invalid'], 'Invalid message')
        self.assertEqual(field1.error_messages['min_value'], 'Min value message')
        self.assertEqual(field1.error_messages['max_value'], 'Max value message')

    def test_field_deepcopy_error_messages_object_identity(self):
        """
        Test that the error_messages dict itself is a different object after deepcopy.
        """
        field1 = CharField(error_messages={'required': 'Custom'})
        field2 = copy.deepcopy(field1)

        # The error_messages dictionaries should be different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)
