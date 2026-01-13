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


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))


class FieldDeepCopyTests(SimpleTestCase):
    def test_field_deepcopy_copies_error_messages(self):
        """
        Test that __deepcopy__ creates independent error_messages dictionaries.
        Regression test for bug where error_messages were shared between copies.
        """
        # Create a field with custom error messages
        field1 = CharField(error_messages={'required': 'Custom required message'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify they are different objects
        self.assertIsNot(field1, field2)
        self.assertIsNot(field1.widget, field2.widget)

        # The bug: error_messages should be different dictionaries
        self.assertIsNot(
            field1.error_messages, field2.error_messages,
            "error_messages dictionaries should be independent after deepcopy"
        )

        # Modify field2's error messages
        field2.error_messages['required'] = 'Modified message'

        # Check that field1 is not affected
        self.assertEqual(
            field1.error_messages['required'], 'Custom required message',
            "Modifying field2's error_messages should not affect field1"
        )
        self.assertEqual(
            field2.error_messages['required'], 'Modified message'
        )

    def test_field_deepcopy_preserves_error_messages_content(self):
        """
        Test that deepcopy preserves the content of error_messages.
        """
        custom_messages = {
            'required': 'This is required',
            'invalid': 'This is invalid',
            'max_length': 'Too long',
        }
        field1 = CharField(error_messages=custom_messages)
        field2 = copy.deepcopy(field1)

        # Verify content is preserved
        self.assertEqual(field2.error_messages['required'], 'This is required')
        self.assertEqual(field2.error_messages['invalid'], 'This is invalid')
        self.assertEqual(field2.error_messages['max_length'], 'Too long')

    def test_form_instances_have_independent_error_messages(self):
        """
        Test that form instances have independent error messages when
        modifying them dynamically.
        """
        class MyForm(Form):
            name = CharField()

            def __init__(self, instance_id, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages
                self.fields['name'].error_messages['required'] = f'Error for instance {instance_id}'

        # Create two form instances
        form1 = MyForm(instance_id=1)
        form2 = MyForm(instance_id=2)

        msg1 = form1.fields['name'].error_messages['required']
        msg2 = form2.fields['name'].error_messages['required']

        # They should be different because each form instance should have its own field copies
        self.assertEqual(msg1, 'Error for instance 1')
        self.assertEqual(msg2, 'Error for instance 2')
        self.assertNotEqual(msg1, msg2)
