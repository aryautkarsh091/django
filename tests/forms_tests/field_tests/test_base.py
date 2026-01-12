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
        Test that __deepcopy__ creates an independent copy of error_messages.
        """
        original_field = CharField(
            max_length=10,
            error_messages={'required': 'This is required', 'max_length': 'Too long'}
        )
        copied_field = copy.deepcopy(original_field)

        # Verify the error_messages dict is copied, not shared
        self.assertIsNot(original_field.error_messages, copied_field.error_messages)
        self.assertEqual(original_field.error_messages, copied_field.error_messages)

        # Modify the copied field's error messages
        copied_field.error_messages['required'] = 'Modified message'

        # Verify the original field's error messages are not affected
        self.assertEqual(original_field.error_messages['required'], 'This is required')
        self.assertEqual(copied_field.error_messages['required'], 'Modified message')

    def test_form_field_independence(self):
        """
        Test that form instances have independent field error_messages.
        This is a regression test for the issue where all form instances
        shared the same error_messages dictionary.
        """
        class ProfileForm(Form):
            name = CharField()

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages
                self.fields['name'].error_messages['required'] = 'Name is required'

        # Create two form instances
        form1 = ProfileForm()
        form2 = ProfileForm()

        # Modify form1's error message
        form1.fields['name'].error_messages['required'] = 'Custom message for form1'

        # Verify form2's error message is not affected
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Name is required')

    def test_field_deepcopy_with_multiple_modifications(self):
        """
        Test that multiple deep copies maintain independence.
        """
        original = CharField(error_messages={'required': 'Original'})
        copy1 = copy.deepcopy(original)
        copy2 = copy.deepcopy(original)
        copy3 = copy.deepcopy(copy1)

        # Modify each copy
        original.error_messages['required'] = 'Modified Original'
        copy1.error_messages['required'] = 'Modified Copy 1'
        copy2.error_messages['required'] = 'Modified Copy 2'
        copy3.error_messages['required'] = 'Modified Copy 3'

        # Verify all are independent
        self.assertEqual(original.error_messages['required'], 'Modified Original')
        self.assertEqual(copy1.error_messages['required'], 'Modified Copy 1')
        self.assertEqual(copy2.error_messages['required'], 'Modified Copy 2')
        self.assertEqual(copy3.error_messages['required'], 'Modified Copy 3')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
