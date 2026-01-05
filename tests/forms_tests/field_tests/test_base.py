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

    def test_field_deepcopies_error_messages(self):
        # Test that error_messages dict is deep copied
        field = Field()
        field_copy = copy.deepcopy(field)

        # Modifying the copy's error_messages should not affect the original
        field_copy.error_messages['required'] = 'Custom required message'
        self.assertNotEqual(
            field.error_messages['required'],
            field_copy.error_messages['required']
        )

        # Test with custom error messages
        field2 = Field(error_messages={'required': 'Original message'})
        field2_copy = copy.deepcopy(field2)
        field2_copy.error_messages['required'] = 'Modified message'
        self.assertEqual(field2.error_messages['required'], 'Original message')
        self.assertEqual(field2_copy.error_messages['required'], 'Modified message')

        # Test that the error_messages dict itself is a different object
        self.assertIsNot(field.error_messages, field_copy.error_messages)
        self.assertIsNot(field2.error_messages, field2_copy.error_messages)

    def test_field_deepcopies_error_messages_in_form(self):
        # Test the real-world scenario: multiple form instances should have
        # independent error messages for their fields
        from django.forms import CharField

        class ProfileForm(Form):
            name = CharField()

        # Create two form instances
        form1 = ProfileForm()
        form2 = ProfileForm()

        # Modify error_messages in one form's field
        form1.fields['name'].error_messages['required'] = 'Name is required for form1'

        # The other form should still have the default error message
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )
        self.assertIn('This field is required', str(form2.fields['name'].error_messages['required']))


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
