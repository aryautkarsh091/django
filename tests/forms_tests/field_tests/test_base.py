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
        Test that error_messages are not shared between field instances.
        Regression test for issue where __deepcopy__ didn't deep copy
        error_messages, causing all copies to share the same dictionary.
        """
        # Test with direct deepcopy
        field1 = CharField(max_length=10)
        field2 = copy.deepcopy(field1)

        # Modify field1's error_messages
        field1.error_messages['required'] = 'Custom required message'

        # field2 should not be affected
        self.assertNotEqual(field1.error_messages['required'], field2.error_messages['required'])
        self.assertIsNot(field1.error_messages, field2.error_messages)

    def test_form_fields_do_not_share_error_messages(self):
        """
        Test that form fields in different form instances do not share
        error_messages dictionaries.
        """
        class TestForm(Form):
            name = CharField(max_length=10)

        # Create two separate instances of the form
        form1 = TestForm()
        form2 = TestForm()

        # Modify the error_messages of form1's field
        form1.fields['name'].error_messages['required'] = 'Form1 custom error'

        # form2's field should not be affected
        self.assertNotEqual(
            form1.fields['name'].error_messages['required'],
            form2.fields['name'].error_messages['required']
        )
        self.assertIsNot(
            form1.fields['name'].error_messages,
            form2.fields['name'].error_messages
        )


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
