"""
Tests for __deepcopy__ in form fields, ensuring proper isolation
of error_messages and other mutable attributes.
"""
import copy

from django.forms import (
    CharField, ChoiceField, DateField, Form, IntegerField,
    MultiValueField, TimeField,
)
from django.test import SimpleTestCase


class FieldDeepcopyTest(SimpleTestCase):
    """
    Test that field.__deepcopy__() properly deep copies error_messages
    to ensure field instances are properly isolated.
    """

    def test_field_deepcopy_isolates_error_messages(self):
        """
        Test that deepcopy creates independent error_messages dictionaries.
        Modifying one field's error_messages should not affect another field's.
        """
        # Create original field
        field1 = CharField(error_messages={'required': 'Original required message'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify initial state
        self.assertEqual(field1.error_messages['required'], 'Original required message')
        self.assertEqual(field2.error_messages['required'], 'Original required message')

        # Modify field2's error_messages
        field2.error_messages['required'] = 'Modified required message'

        # Verify field1 is not affected
        self.assertEqual(field1.error_messages['required'], 'Original required message')
        self.assertEqual(field2.error_messages['required'], 'Modified required message')

        # Verify they are different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_field_deepcopy_isolates_nested_error_message_values(self):
        """
        Test that deeply nested mutable values in error_messages are also copied.
        """
        # Create a field with a mutable value in error_messages
        field1 = CharField()
        field1.error_messages['custom'] = ['item1', 'item2']

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Modify the list in field2
        field2.error_messages['custom'].append('item3')

        # Verify field1's list is not affected
        self.assertEqual(len(field1.error_messages['custom']), 2)
        self.assertEqual(len(field2.error_messages['custom']), 3)

    def test_form_instances_have_isolated_field_error_messages(self):
        """
        Test that different form instances have isolated field error_messages.
        This is the main use case mentioned in the bug report.
        """
        class TestForm(Form):
            name = CharField()
            age = IntegerField()

        # Create two form instances
        form1 = TestForm()
        form2 = TestForm()

        # Verify they have different field instances
        self.assertIsNot(form1.fields['name'], form2.fields['name'])
        self.assertIsNot(form1.fields['name'].error_messages, form2.fields['name'].error_messages)

        # Modify form1's field error message
        original_message = form1.fields['name'].error_messages['required']
        form1.fields['name'].error_messages['required'] = 'Custom required message for form1'

        # Verify form2 is not affected
        self.assertEqual(form2.fields['name'].error_messages['required'], original_message)
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Custom required message for form1')

    def test_form_field_modification_does_not_affect_other_instances(self):
        """
        Test the specific scenario from the bug report: modifying error messages
        in one form instance should not affect other instances.
        """
        class ProfileForm(Form):
            username = CharField()
            email = CharField()

        # Create multiple instances
        form1 = ProfileForm()
        form2 = ProfileForm()
        form3 = ProfileForm()

        # Store original message
        original_username_msg = form1.fields['username'].error_messages['required']

        # Modify error message in form1
        form1.fields['username'].error_messages['required'] = 'Form1 custom message'

        # Verify other forms are not affected
        self.assertEqual(form2.fields['username'].error_messages['required'], original_username_msg)
        self.assertEqual(form3.fields['username'].error_messages['required'], original_username_msg)
        self.assertEqual(form1.fields['username'].error_messages['required'], 'Form1 custom message')

    def test_field_deepcopy_copies_validators_list(self):
        """
        Test that validators list is properly copied (this already works).
        """
        field1 = CharField(max_length=10)
        field2 = copy.deepcopy(field1)

        # Verify validators are copied
        self.assertEqual(len(field1.validators), len(field2.validators))

        # Verify they are different list objects
        self.assertIsNot(field1.validators, field2.validators)

    def test_field_deepcopy_copies_widget(self):
        """
        Test that widget is properly deep copied (this already works).
        """
        field1 = CharField()
        field2 = copy.deepcopy(field1)

        # Verify widgets are different objects
        self.assertIsNot(field1.widget, field2.widget)

    def test_choicefield_deepcopy_isolates_error_messages(self):
        """
        Test that ChoiceField's __deepcopy__ also properly copies error_messages.
        """
        field1 = ChoiceField(
            choices=[('a', 'A'), ('b', 'B')],
            error_messages={'required': 'Custom required', 'invalid_choice': 'Custom invalid'}
        )
        field2 = copy.deepcopy(field1)

        # Modify field2's error_messages
        field2.error_messages['required'] = 'Modified required'

        # Verify field1 is not affected
        self.assertEqual(field1.error_messages['required'], 'Custom required')
        self.assertEqual(field2.error_messages['required'], 'Modified required')
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_multivaluefield_deepcopy_isolates_error_messages(self):
        """
        Test that MultiValueField's __deepcopy__ also properly copies error_messages.
        """
        # Create a simple MultiValueField subclass
        class TestMultiValueField(MultiValueField):
            def compress(self, data_list):
                return None

        field1 = TestMultiValueField(
            fields=(DateField(), TimeField()),
            error_messages={'required': 'Custom required', 'invalid': 'Custom invalid'}
        )
        field2 = copy.deepcopy(field1)

        # Modify field2's error_messages
        field2.error_messages['required'] = 'Modified required'

        # Verify field1 is not affected
        self.assertEqual(field1.error_messages['required'], 'Custom required')
        self.assertEqual(field2.error_messages['required'], 'Modified required')
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_dynamic_error_message_modification_in_forms(self):
        """
        Test the exact scenario from the bug report: Forms that modify error messages
        of their fields dynamically should not affect other form instances.

        This simulates a common pattern where forms customize error messages based on
        instance-specific logic (e.g., based on user permissions, language, or context).
        """
        class DynamicProfileForm(Form):
            username = CharField()
            email = CharField()

            def __init__(self, custom_messages=False, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Simulate dynamic modification of error messages
                if custom_messages:
                    self.fields['username'].error_messages['required'] = 'Username is mandatory!'
                    self.fields['email'].error_messages['required'] = 'Email is mandatory!'

        # Create forms with different configurations
        form_default = DynamicProfileForm(custom_messages=False)
        form_custom = DynamicProfileForm(custom_messages=True)
        form_another_default = DynamicProfileForm(custom_messages=False)

        # Verify that forms with custom_messages have modified error messages
        self.assertEqual(form_custom.fields['username'].error_messages['required'], 'Username is mandatory!')
        self.assertEqual(form_custom.fields['email'].error_messages['required'], 'Email is mandatory!')

        # Verify that forms without custom_messages retain the default messages
        self.assertEqual(form_default.fields['username'].error_messages['required'], 'This field is required.')
        self.assertEqual(form_another_default.fields['username'].error_messages['required'], 'This field is required.')

        # Verify complete isolation between form instances
        self.assertIsNot(form_default.fields['username'], form_custom.fields['username'])
        self.assertIsNot(form_default.fields['username'].error_messages, form_custom.fields['username'].error_messages)
        self.assertIsNot(form_default.fields['username'].error_messages, form_another_default.fields['username'].error_messages)
