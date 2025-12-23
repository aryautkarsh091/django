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


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))


class FieldDeepCopyTests(SimpleTestCase):
    def test_field_deepcopy_error_messages(self):
        """
        Test that __deepcopy__ creates a deep copy of error_messages dict.
        When a field is deep copied, the error_messages should be a separate
        dict instance, not shared between the original and the copy.
        """
        import copy
        from django.forms import CharField

        # Create a field with custom error message
        field1 = CharField(error_messages={'required': 'Custom required message'})
        field2 = copy.deepcopy(field1)

        # Modify error_messages on field1
        field1.error_messages['required'] = 'Modified message'

        # field2 should still have the original message
        self.assertEqual(field2.error_messages['required'], 'Custom required message')
        self.assertEqual(field1.error_messages['required'], 'Modified message')

        # error_messages should be different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_form_fields_dont_share_error_messages(self):
        """
        Test that form instances don't share error_messages between their fields.
        Each form instance should have its own copy of field error_messages.
        """
        from django.forms import Form, CharField

        class TestForm(Form):
            name = CharField(error_messages={'required': 'Name is required'})

        form1 = TestForm()
        form2 = TestForm()

        # Modify error_messages on form1's field
        form1.fields['name'].error_messages['required'] = 'Modified in form1'

        # form2 should still have the original message
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Name is required')

        # error_messages should be different objects
        self.assertIsNot(
            form1.fields['name'].error_messages,
            form2.fields['name'].error_messages
        )

    def test_field_deepcopy_error_messages_new_keys(self):
        """
        Test that adding new keys to error_messages doesn't affect the copy.
        """
        import copy
        from django.forms import CharField

        field1 = CharField(error_messages={'required': 'This is required'})
        field2 = copy.deepcopy(field1)

        # Add a new key to field1's error_messages
        field1.error_messages['custom'] = 'Custom error message'

        # field2 should not have the new key
        self.assertNotIn('custom', field2.error_messages)
        self.assertIn('custom', field1.error_messages)
