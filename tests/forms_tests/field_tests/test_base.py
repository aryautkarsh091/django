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

        When a field is deep copied (e.g., when Form instantiates fields),
        the error_messages dictionary should be deep copied so that
        modifications to one field's error messages don't affect other copies.
        """
        # Test with direct deepcopy
        field1 = CharField(error_messages={'required': 'Original required message'})
        field2 = copy.deepcopy(field1)

        # Modify error_messages dictionary on field2
        field2.error_messages['required'] = 'Modified required message'

        # field1's error messages should remain unchanged
        self.assertEqual(field1.error_messages['required'], 'Original required message')
        self.assertEqual(field2.error_messages['required'], 'Modified required message')

        # Test adding a new key to error_messages
        field2.error_messages['custom'] = 'Custom error'
        self.assertNotIn('custom', field1.error_messages)
        self.assertIn('custom', field2.error_messages)

        # Test with Form instantiation (which uses deepcopy internally)
        class TestForm(Form):
            field1 = CharField(error_messages={'required': 'Custom error'})
            field2 = CharField(error_messages={'required': 'Custom error'})

        form1 = TestForm()
        form2 = TestForm()

        # Modify error messages on form1's field1
        form1.fields['field1'].error_messages['required'] = 'Form1 modified'

        # form2's fields should not be affected
        self.assertEqual(form2.fields['field1'].error_messages['required'], 'Custom error')
        self.assertEqual(form2.fields['field2'].error_messages['required'], 'Custom error')

        # form1's field2 should also not be affected
        self.assertEqual(form1.fields['field2'].error_messages['required'], 'Custom error')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
