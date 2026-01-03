import copy

from django.forms import CharField, ChoiceField, Field, Form, IntegerField, Select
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
        Field.__deepcopy__() should deep copy the error_messages dictionary
        so that each field instance has its own independent copy.
        """
        field1 = Field()
        field2 = copy.deepcopy(field1)

        # Modifying field1's error_messages should not affect field2
        field1.error_messages['custom'] = 'Custom error'
        self.assertNotIn('custom', field2.error_messages)

        # Modifying existing error messages should also be independent
        field1.error_messages['required'] = 'Modified required message'
        self.assertNotEqual(
            field1.error_messages['required'],
            field2.error_messages['required']
        )

    def test_form_field_deepcopy_independence(self):
        """
        Each form instance should have independent error_messages
        for its fields, even when the form is instantiated multiple times.
        """
        class TestForm(Form):
            username = Field()

        form1 = TestForm()
        form2 = TestForm()

        # Modify form1's field error_messages
        form1.fields['username'].error_messages['custom'] = 'Custom error from form1'

        # form2 should not be affected
        self.assertNotIn('custom', form2.fields['username'].error_messages)

        # Modify existing error message
        form1.fields['username'].error_messages['required'] = 'Modified by form1'
        self.assertNotEqual(
            form1.fields['username'].error_messages['required'],
            form2.fields['username'].error_messages['required']
        )

    def test_field_subclass_error_messages_deepcopy(self):
        """
        Error messages should be independent across field subclasses
        when using deepcopy, including CharField, IntegerField, etc.
        """
        # Test with CharField
        char_field1 = CharField(max_length=10)
        char_field2 = copy.deepcopy(char_field1)
        char_field1.error_messages['custom'] = 'Custom char error'
        self.assertNotIn('custom', char_field2.error_messages)

        # Test with IntegerField
        int_field1 = IntegerField()
        int_field2 = copy.deepcopy(int_field1)
        int_field1.error_messages['invalid'] = 'Custom invalid error'
        # int_field2 should still have the original 'invalid' error message
        self.assertNotEqual(
            int_field1.error_messages.get('invalid'),
            int_field2.error_messages.get('invalid')
        )


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
