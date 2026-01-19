import copy
from django.forms import CharField, IntegerField, MultiValueField, ChoiceField
from django.test import SimpleTestCase


class FieldDeepCopyTest(SimpleTestCase):
    """Tests for Field.__deepcopy__() method."""

    def test_field_deepcopy_error_messages(self):
        """
        Test that __deepcopy__ creates independent error_messages dictionaries.
        Modifying error_messages on one field should not affect the copy.
        """
        # Create a field with custom error messages
        field1 = CharField(error_messages={'required': 'Custom required message'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify they have the same initial values
        self.assertEqual(field1.error_messages['required'], field2.error_messages['required'])

        # Modify error_messages on field1
        field1.error_messages['required'] = 'Modified message'

        # Verify field2's error_messages are not affected
        self.assertEqual(field1.error_messages['required'], 'Modified message')
        self.assertEqual(field2.error_messages['required'], 'Custom required message')

        # Verify they are different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_field_deepcopy_error_messages_dict_modification(self):
        """
        Test that __deepcopy__ creates independent error_messages dictionaries.
        Adding new keys to error_messages on one field should not affect the copy.
        """
        field1 = IntegerField()
        field2 = copy.deepcopy(field1)

        # Add a new error message to field1
        field1.error_messages['custom_error'] = 'Custom error'

        # Verify field2 doesn't have the new error message
        self.assertIn('custom_error', field1.error_messages)
        self.assertNotIn('custom_error', field2.error_messages)

        # Verify they are different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_field_deepcopy_nested_error_messages(self):
        """
        Test that nested mutable objects in error_messages are also deep copied.
        """
        # Create a field with nested mutable error message
        field1 = CharField()
        # Store a mutable object as an error message (edge case)
        field1.error_messages['params'] = {'key': 'value'}

        field2 = copy.deepcopy(field1)

        # Modify the nested object in field1
        field1.error_messages['params']['key'] = 'modified'

        # Verify field2's nested object is not affected
        self.assertEqual(field1.error_messages['params']['key'], 'modified')
        self.assertEqual(field2.error_messages['params']['key'], 'value')

    def test_multivaluefield_deepcopy_error_messages(self):
        """
        Test that MultiValueField's __deepcopy__ also properly handles error_messages.
        """
        field1 = MultiValueField(fields=[CharField(), IntegerField()])
        field2 = copy.deepcopy(field1)

        # Modify error_messages on field1
        field1.error_messages['invalid'] = 'Modified invalid message'

        # Verify field2's error_messages are not affected
        self.assertNotEqual(field1.error_messages['invalid'], field2.error_messages['invalid'])
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_choicefield_deepcopy_error_messages(self):
        """
        Test that ChoiceField's __deepcopy__ properly handles error_messages.
        ChoiceField has its own __deepcopy__ that calls super().__deepcopy__.
        """
        field1 = ChoiceField(choices=[('a', 'A'), ('b', 'B')])
        field2 = copy.deepcopy(field1)

        # Modify error_messages on field1
        field1.error_messages['invalid_choice'] = 'Modified choice message'

        # Verify field2's error_messages are not affected
        self.assertNotEqual(field1.error_messages['invalid_choice'],
                           field2.error_messages['invalid_choice'])
        self.assertIsNot(field1.error_messages, field2.error_messages)
