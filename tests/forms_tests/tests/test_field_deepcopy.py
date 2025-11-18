import copy

from django.forms import CharField, Form
from django.test import SimpleTestCase


class FieldDeepCopyTest(SimpleTestCase):
    """
    Tests for Field.__deepcopy__() to ensure error_messages are properly deep copied.
    """

    def test_field_deepcopy_error_messages_independence(self):
        """
        Test that error_messages dict is deep copied and modifications to one
        field don't affect other fields.
        """
        # Create a field with custom error messages
        field1 = CharField(error_messages={'required': 'Field 1 required'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify they have the same error messages initially
        self.assertEqual(field1.error_messages['required'], 'Field 1 required')
        self.assertEqual(field2.error_messages['required'], 'Field 1 required')

        # Modify field2's error messages
        field2.error_messages['required'] = 'Field 2 required'

        # Verify field1's error messages are unchanged (this would fail before the fix)
        self.assertEqual(field1.error_messages['required'], 'Field 1 required')
        self.assertEqual(field2.error_messages['required'], 'Field 2 required')

        # Verify the dicts are different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_field_deepcopy_error_messages_dict_modification(self):
        """
        Test that modifying the error_messages dict itself (adding/removing keys)
        doesn't affect the copied field.
        """
        field1 = CharField(error_messages={'required': 'Original required'})
        field2 = copy.deepcopy(field1)

        # Add a new error message to field2
        field2.error_messages['custom_error'] = 'Custom error'

        # Verify field1 doesn't have the new error message
        self.assertIn('custom_error', field2.error_messages)
        self.assertNotIn('custom_error', field1.error_messages)

    def test_form_field_independence(self):
        """
        Test the real-world scenario: multiple form instances should have
        independent field error messages.
        """
        class ProfileForm(Form):
            name = CharField()

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages
                self.fields['name'].error_messages['required'] = f'Name required for {id(self)}'

        # Create two form instances
        form1 = ProfileForm()
        form2 = ProfileForm()

        # Each form should have its own error message
        form1_msg = form1.fields['name'].error_messages['required']
        form2_msg = form2.fields['name'].error_messages['required']

        self.assertIn(str(id(form1)), form1_msg)
        self.assertIn(str(id(form2)), form2_msg)
        self.assertNotEqual(form1_msg, form2_msg)

    def test_field_deepcopy_preserves_default_error_messages(self):
        """
        Test that default error messages from parent classes are preserved
        after deepcopy.
        """
        field1 = CharField()
        field2 = copy.deepcopy(field1)

        # Both should have the default 'required' message
        self.assertIn('required', field1.error_messages)
        self.assertIn('required', field2.error_messages)

        # Verify they are different dict objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_field_deepcopy_nested_error_message_values(self):
        """
        Test that if error message values are mutable objects,
        they are also properly copied (though typically they are strings).
        """
        # This is an edge case - error messages should typically be strings,
        # but let's ensure proper deep copying behavior
        field1 = CharField()
        field2 = copy.deepcopy(field1)

        # Modify field2's error messages
        original_required = field1.error_messages['required']
        field2.error_messages['required'] = 'Modified'

        # Verify field1 is unchanged
        self.assertEqual(field1.error_messages['required'], original_required)
        self.assertEqual(field2.error_messages['required'], 'Modified')
