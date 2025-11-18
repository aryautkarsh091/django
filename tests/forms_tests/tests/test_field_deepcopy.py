"""
Tests for Field.__deepcopy__() method to ensure proper deep copying of error_messages.
"""
import copy

from django.forms import (
    CharField, ChoiceField, EmailField, IntegerField, MultiValueField,
)
from django.test import SimpleTestCase


class FieldDeepCopyTests(SimpleTestCase):
    """Tests for Field.__deepcopy__() error_messages handling."""

    def test_field_deepcopy_error_messages_independent(self):
        """
        Test that deepcopy creates independent error_messages dictionaries.
        Modifying error_messages on a copy should not affect the original.
        """
        field1 = CharField(max_length=10)
        field2 = copy.deepcopy(field1)

        # Verify they are not the same object
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error messages
        field2.error_messages['required'] = 'Custom required message'

        # Verify field1's error messages are unchanged
        self.assertNotEqual(
            field1.error_messages['required'],
            field2.error_messages['required']
        )
        self.assertEqual(field1.error_messages['required'], 'This field is required.')

    def test_field_deepcopy_error_messages_dict_modification(self):
        """
        Test that modifying the error_messages dictionary itself on a copy
        does not affect the original field's dictionary.
        """
        field1 = EmailField()
        field2 = copy.deepcopy(field1)

        # Add a new error message to field2
        field2.error_messages['custom_error'] = 'Custom error'

        # Verify field1 doesn't have the new error message
        self.assertNotIn('custom_error', field1.error_messages)
        self.assertIn('custom_error', field2.error_messages)

    def test_field_deepcopy_with_custom_error_messages(self):
        """
        Test that fields initialized with custom error messages
        are properly deep copied.
        """
        custom_messages = {
            'required': 'Custom required',
            'invalid': 'Custom invalid',
        }
        field1 = IntegerField(error_messages=custom_messages)
        field2 = copy.deepcopy(field1)

        # Verify they are not the same object
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error messages
        field2.error_messages['required'] = 'Modified required'

        # Verify field1's error messages are unchanged
        self.assertEqual(field1.error_messages['required'], 'Custom required')
        self.assertEqual(field2.error_messages['required'], 'Modified required')

    def test_multiple_deepcopy_error_messages_independence(self):
        """
        Test that multiple deepcopies create independent error_messages
        dictionaries for each copy.
        """
        field1 = CharField()
        field2 = copy.deepcopy(field1)
        field3 = copy.deepcopy(field1)

        # Modify each field's error messages differently
        field1.error_messages['required'] = 'Message 1'
        field2.error_messages['required'] = 'Message 2'
        field3.error_messages['required'] = 'Message 3'

        # Verify each field has its own message
        self.assertEqual(field1.error_messages['required'], 'Message 1')
        self.assertEqual(field2.error_messages['required'], 'Message 2')
        self.assertEqual(field3.error_messages['required'], 'Message 3')

    def test_field_deepcopy_preserves_error_messages_content(self):
        """
        Test that deepcopy preserves all error messages from the original field.
        """
        field1 = EmailField(error_messages={
            'required': 'Email required',
            'invalid': 'Invalid email format',
        })
        field2 = copy.deepcopy(field1)

        # Verify all error messages are copied
        self.assertEqual(
            field1.error_messages['required'],
            field2.error_messages['required']
        )
        self.assertEqual(
            field1.error_messages['invalid'],
            field2.error_messages['invalid']
        )

        # Verify they are independent objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_choicefield_deepcopy_error_messages(self):
        """
        Test that ChoiceField properly deep copies error_messages.
        ChoiceField has its own __deepcopy__ that should still inherit
        the error_messages copying from the base Field class.
        """
        field1 = ChoiceField(
            choices=[(1, 'One'), (2, 'Two')],
            error_messages={'required': 'Choice required'}
        )
        field2 = copy.deepcopy(field1)

        # Verify error_messages are independent
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error messages
        field2.error_messages['required'] = 'Modified choice required'

        # Verify field1's error messages are unchanged
        self.assertEqual(field1.error_messages['required'], 'Choice required')
        self.assertEqual(field2.error_messages['required'], 'Modified choice required')

    def test_multivaluefield_deepcopy_error_messages(self):
        """
        Test that MultiValueField properly deep copies error_messages.
        MultiValueField has its own __deepcopy__ that should still inherit
        the error_messages copying from the base Field class.
        """
        class TestMultiValueField(MultiValueField):
            def compress(self, data_list):
                return data_list

        field1 = TestMultiValueField(
            fields=(CharField(), IntegerField()),
            error_messages={'required': 'Multi required'}
        )
        field2 = copy.deepcopy(field1)

        # Verify error_messages are independent
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error messages
        field2.error_messages['required'] = 'Modified multi required'

        # Verify field1's error messages are unchanged
        self.assertEqual(field1.error_messages['required'], 'Multi required')
        self.assertEqual(field2.error_messages['required'], 'Modified multi required')
