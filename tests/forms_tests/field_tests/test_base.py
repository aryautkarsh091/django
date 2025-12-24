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
        """
        Test that __deepcopy__ properly deep copies the error_messages dict.
        Modifying error_messages on a copy should not affect the original.
        """
        field = CharField(error_messages={'required': 'Original required message'})
        field_copy = copy.deepcopy(field)

        # Modify the copy's error_messages
        field_copy.error_messages['required'] = 'Modified required message'

        # Original should remain unchanged
        self.assertEqual(field.error_messages['required'], 'Original required message')
        self.assertEqual(field_copy.error_messages['required'], 'Modified required message')

        # The error_messages dicts should be different objects
        self.assertIsNot(field.error_messages, field_copy.error_messages)

    def test_field_deepcopy_error_messages_in_form(self):
        """
        Test that form instances don't share error_messages across fields.
        This tests the real-world scenario where forms copy their base_fields.
        """
        class TestForm(Form):
            name = CharField()

        form1 = TestForm()
        form2 = TestForm()

        # Modify form1's field error messages
        form1.fields['name'].error_messages['required'] = 'Form1 custom message'

        # form2's field should have the default message
        self.assertNotEqual(
            form2.fields['name'].error_messages['required'],
            'Form1 custom message'
        )

        # The error_messages dicts should be different objects
        self.assertIsNot(
            form1.fields['name'].error_messages,
            form2.fields['name'].error_messages
        )


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
