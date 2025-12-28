import copy

from django.forms import (
    CharField, ChoiceField, Field, Form, IntegerField, MultiValueField, Select,
)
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
        """Test that __deepcopy__ creates a deep copy of error_messages."""
        field = CharField(error_messages={'required': 'Custom required message'})
        field_copy = copy.deepcopy(field)

        # Verify that error_messages dictionaries are separate
        self.assertIsNot(field.error_messages, field_copy.error_messages)
        self.assertEqual(field.error_messages, field_copy.error_messages)

        # Modify the copy's error_messages and ensure original is unaffected
        field_copy.error_messages['required'] = 'Modified message'
        self.assertEqual(field.error_messages['required'], 'Custom required message')
        self.assertEqual(field_copy.error_messages['required'], 'Modified message')

    def test_form_field_error_messages_isolation(self):
        """Test that form instances have isolated error_messages."""
        class TestForm(Form):
            name = CharField()

        form1 = TestForm()
        form2 = TestForm()

        # Modify form1's field error_messages
        form1.fields['name'].error_messages['required'] = 'Form1 custom message'

        # Verify that form2's field is unaffected
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )

    def test_choicefield_deepcopy_error_messages(self):
        """Test that ChoiceField properly inherits error_messages deepcopy."""
        field = ChoiceField(
            choices=[('1', 'One'), ('2', 'Two')],
            error_messages={'required': 'Custom required for choice'}
        )
        field_copy = copy.deepcopy(field)

        # Verify error_messages are separate
        self.assertIsNot(field.error_messages, field_copy.error_messages)
        field_copy.error_messages['required'] = 'Modified choice message'
        self.assertEqual(field.error_messages['required'], 'Custom required for choice')
        self.assertEqual(field_copy.error_messages['required'], 'Modified choice message')

    def test_multivaluefield_deepcopy_error_messages(self):
        """Test that MultiValueField properly inherits error_messages deepcopy."""
        field = MultiValueField(
            fields=(CharField(), IntegerField()),
            error_messages={'required': 'Custom required for multivalue'}
        )
        field_copy = copy.deepcopy(field)

        # Verify error_messages are separate
        self.assertIsNot(field.error_messages, field_copy.error_messages)
        field_copy.error_messages['required'] = 'Modified multivalue message'
        self.assertEqual(field.error_messages['required'], 'Custom required for multivalue')
        self.assertEqual(field_copy.error_messages['required'], 'Modified multivalue message')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
