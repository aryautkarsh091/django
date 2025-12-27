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

    def test_field_deepcopy_copies_error_messages_dict(self):
        """
        Test that deepcopy creates a separate error_messages dictionary
        for each field instance, so modifications don't affect other instances.
        """
        field = Field(error_messages={'required': 'Custom required message'})
        field_copy = copy.deepcopy(field)

        # Verify they start with the same messages
        self.assertEqual(field.error_messages['required'], 'Custom required message')
        self.assertEqual(field_copy.error_messages['required'], 'Custom required message')

        # Modify the copy's error_messages dictionary
        field_copy.error_messages['required'] = 'Modified message'

        # Verify the original is not affected
        self.assertEqual(field.error_messages['required'], 'Custom required message')
        self.assertEqual(field_copy.error_messages['required'], 'Modified message')

        # Verify they are different dictionaries
        self.assertIsNot(field.error_messages, field_copy.error_messages)

    def test_field_deepcopy_error_messages_in_forms(self):
        """
        Test that multiple form instances have isolated error_messages
        dictionaries for their fields.
        """
        class TestForm(Form):
            name = Field(error_messages={'required': 'Name is required'})

        form1 = TestForm()
        form2 = TestForm()

        # Verify they start with the same messages
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Name is required')
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Name is required')

        # Modify form1's error message
        form1.fields['name'].error_messages['required'] = 'Form1 custom message'

        # Verify form2 is not affected
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Form1 custom message')
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Name is required')

        # Verify they are different dictionaries
        self.assertIsNot(form1.fields['name'].error_messages, form2.fields['name'].error_messages)

    def test_field_deepcopy_error_messages_add_new_key(self):
        """
        Test that adding a new key to error_messages in one copy doesn't
        affect other copies.
        """
        field = Field(error_messages={'required': 'This field is required.'})
        field_copy = copy.deepcopy(field)

        # Add a new error message to the copy
        field_copy.error_messages['custom'] = 'Custom error'

        # Verify the original doesn't have the new key
        self.assertIn('custom', field_copy.error_messages)
        self.assertNotIn('custom', field.error_messages)

        # Verify they still have the original key
        self.assertIn('required', field.error_messages)
        self.assertIn('required', field_copy.error_messages)


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
