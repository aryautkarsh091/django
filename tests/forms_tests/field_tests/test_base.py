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
        # Test that __deepcopy__ creates a deep copy of error_messages dictionary
        field1 = CharField(max_length=100, error_messages={'required': 'Custom required message'})
        field2 = copy.deepcopy(field1)

        # The error_messages dictionaries should be different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modifying field2's error message should not affect field1
        field2.error_messages['required'] = 'Modified message'
        self.assertEqual(field1.error_messages['required'], 'Custom required message')
        self.assertEqual(field2.error_messages['required'], 'Modified message')

        # Adding a new error message to field2 should not affect field1
        field2.error_messages['invalid'] = 'Invalid message'
        self.assertNotIn('invalid', field1.error_messages)
        self.assertIn('invalid', field2.error_messages)

    def test_form_field_deepcopy_error_messages_isolation(self):
        # Test that form instances have isolated error_messages
        class ProfileForm(Form):
            username = CharField(max_length=100)

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages
                self.fields['username'].error_messages['required'] = 'Username is required!'

        # Create two instances of the same form
        form1 = ProfileForm()
        form2 = ProfileForm()

        # Modify form2's error message further
        form2.fields['username'].error_messages['required'] = 'Different username message'

        # The error_messages should be isolated between form instances
        self.assertIsNot(
            form1.fields['username'].error_messages,
            form2.fields['username'].error_messages
        )
        self.assertEqual(
            form1.fields['username'].error_messages['required'],
            'Username is required!'
        )
        self.assertEqual(
            form2.fields['username'].error_messages['required'],
            'Different username message'
        )


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
