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
        # Create a field with custom error messages
        field1 = CharField(required=True, error_messages={'required': 'Custom required message'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify that error_messages dictionaries are not the same object
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Verify that modifying field2's error messages doesn't affect field1
        field2.error_messages['required'] = 'Modified message'
        self.assertEqual(field1.error_messages['required'], 'Custom required message')
        self.assertEqual(field2.error_messages['required'], 'Modified message')

        # Also test adding new error messages
        field2.error_messages['new_error'] = 'New error message'
        self.assertNotIn('new_error', field1.error_messages)
        self.assertIn('new_error', field2.error_messages)

    def test_form_instances_have_independent_field_error_messages(self):
        # Test the original bug report scenario where form instances
        # share error messages when fields are deep copied
        class ProfileForm(Form):
            name = CharField(required=True)

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages
                self.fields['name'].error_messages['required'] = 'Name is required for this profile'

        form1 = ProfileForm()
        form2 = ProfileForm()

        # Each form instance should have its own error messages
        self.assertIsNot(form1.fields['name'].error_messages, form2.fields['name'].error_messages)

        # Modify one form's error messages
        form1.fields['name'].error_messages['required'] = 'Form1 specific message'

        # Verify that form2's error messages are unchanged
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Name is required for this profile')
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Form1 specific message')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
