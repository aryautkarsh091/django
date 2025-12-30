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
        Test that __deepcopy__ performs a deep copy of error_messages dict.
        """
        # Create a field with custom error messages
        field1 = CharField(error_messages={'required': 'Field 1 is required'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Modify error_messages in field2
        field2.error_messages['required'] = 'Field 2 is required'

        # The error messages should be different (not shared)
        self.assertEqual(field1.error_messages['required'], 'Field 1 is required')
        self.assertEqual(field2.error_messages['required'], 'Field 2 is required')

        # Verify they are different dict instances
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_field_deepcopy_error_messages_not_shared_across_forms(self):
        """
        Test that form field instances have isolated error_messages.
        This is particularly important since forms deep copy fields.
        """
        class ProfileForm(Form):
            name = CharField()

        # Create two form instances
        form1 = ProfileForm()
        form2 = ProfileForm()

        # Modify error messages in form1's name field
        form1.fields['name'].error_messages['required'] = 'Form 1 name is required'

        # Form2's name field should still have the default error message
        self.assertNotEqual(
            form2.fields['name'].error_messages['required'],
            'Form 1 name is required'
        )

        # Verify they are different dict instances
        self.assertIsNot(
            form1.fields['name'].error_messages,
            form2.fields['name'].error_messages
        )

    def test_field_deepcopy_error_messages_dict_mutations(self):
        """
        Test that adding new keys to error_messages doesn't affect copies.
        """
        field1 = CharField(error_messages={'required': 'Original required'})
        field2 = copy.deepcopy(field1)

        # Add a new error message to field2
        field2.error_messages['custom_error'] = 'Custom error'

        # field1 should not have this new error message
        self.assertNotIn('custom_error', field1.error_messages)
        self.assertIn('custom_error', field2.error_messages)


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
