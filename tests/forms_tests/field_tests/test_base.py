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
        Test that __deepcopy__ creates a deep copy of the error_messages dict,
        so that modifying error messages on a copied field doesn't affect the
        original field.
        """
        field1 = CharField(max_length=10, error_messages={'required': 'Original message'})
        field2 = copy.deepcopy(field1)

        # Verify they are different objects
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error message
        field2.error_messages['required'] = 'Modified message'

        # Verify field1 is not affected
        self.assertEqual(field1.error_messages['required'], 'Original message')
        self.assertEqual(field2.error_messages['required'], 'Modified message')

    def test_form_field_error_messages_isolation(self):
        """
        Test that different form instances have isolated error_messages dicts
        for their fields, as forms deep copy fields on instantiation.
        """
        class MyForm(Form):
            name = CharField(max_length=10)

        form1 = MyForm()
        form2 = MyForm()

        # Verify they are different objects
        self.assertIsNot(
            form1.fields['name'].error_messages,
            form2.fields['name'].error_messages
        )

        # Modify form2's field error message
        form2.fields['name'].error_messages['required'] = 'Custom form2 message'

        # Verify form1 is not affected
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
