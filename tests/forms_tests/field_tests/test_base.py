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

    def test_field_deepcopies_error_messages(self):
        """
        Test that __deepcopy__ creates independent copies of error_messages.
        """
        field1 = CharField(error_messages={'required': 'Custom required message'})
        field2 = copy.deepcopy(field1)

        # Verify they are different objects
        self.assertIsNot(field1, field2)

        # Verify error_messages dictionaries are different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error_messages
        field2.error_messages['required'] = 'Modified message'

        # Check that field1's error_messages are NOT affected
        self.assertEqual(field1.error_messages['required'], 'Custom required message')
        self.assertEqual(field2.error_messages['required'], 'Modified message')

        # Add a new key to field2
        field2.error_messages['custom_error'] = 'Custom error'

        # Verify field1 doesn't have the new key
        self.assertNotIn('custom_error', field1.error_messages)
        self.assertIn('custom_error', field2.error_messages)

    def test_form_field_instances_have_independent_error_messages(self):
        """
        Test that different form instances have independent field error_messages.
        """
        class TestForm(Form):
            name = CharField()

        # Create two form instances
        form1 = TestForm()
        form2 = TestForm()

        # Get the fields (which are deep copied during form instantiation)
        field1 = form1.fields['name']
        field2 = form2.fields['name']

        # Verify they are different objects
        self.assertIsNot(field1, field2)
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error messages
        original_message = field1.error_messages['required']
        field2.error_messages['required'] = 'Modified in form2'

        # Verify field1 is not affected
        self.assertEqual(field1.error_messages['required'], original_message)
        self.assertEqual(field2.error_messages['required'], 'Modified in form2')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
