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

    def test_field_deepcopy_error_messages(self):
        """Test that __deepcopy__ creates independent error_messages dicts."""
        # Test with a simple field
        original_field = CharField(error_messages={'required': 'Original required'})
        copied_field = copy.deepcopy(original_field)

        # Modify the copied field's error messages
        copied_field.error_messages['required'] = 'Modified required'

        # Original field's error messages should remain unchanged
        self.assertEqual(original_field.error_messages['required'], 'Original required')
        self.assertEqual(copied_field.error_messages['required'], 'Modified required')

    def test_field_deepcopy_error_messages_in_forms(self):
        """Test that form instances have independent error_messages."""
        class TestForm(Form):
            name = CharField()

        # Create two form instances
        form1 = TestForm()
        form2 = TestForm()

        # Modify error messages in form1
        form1.fields['name'].error_messages['required'] = 'Form1 required'

        # form2 should still have the default error message
        self.assertNotEqual(
            form2.fields['name'].error_messages['required'],
            'Form1 required'
        )
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Form1 required')

    def test_field_deepcopy_error_messages_nested_modification(self):
        """Test that nested error message modifications are isolated."""
        original_field = CharField(error_messages={'required': 'Original'})
        copied_field = copy.deepcopy(original_field)

        # Add a new error message to the copy
        copied_field.error_messages['custom_error'] = 'Custom error'

        # Original should not have the new error message
        self.assertNotIn('custom_error', original_field.error_messages)
        self.assertIn('custom_error', copied_field.error_messages)


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
