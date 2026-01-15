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
        Test that __deepcopy__ creates an independent copy of error_messages.
        """
        field1 = CharField(error_messages={'required': 'Custom required message'})
        field2 = copy.deepcopy(field1)

        # Modify field2's error_messages
        field2.error_messages['required'] = 'Modified required message'
        field2.error_messages['new_error'] = 'New error message'

        # field1's error_messages should remain unchanged
        self.assertEqual(field1.error_messages['required'], 'Custom required message')
        self.assertNotIn('new_error', field1.error_messages)

        # field2's error_messages should have the modifications
        self.assertEqual(field2.error_messages['required'], 'Modified required message')
        self.assertIn('new_error', field2.error_messages)

    def test_form_field_instances_have_isolated_error_messages(self):
        """
        Test that different form instances have isolated error_messages when
        modified dynamically.
        """
        class ProfileForm(Form):
            name = CharField()

            def __init__(self, *args, instance_id=None, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages
                if instance_id:
                    self.fields['name'].error_messages['required'] = f'Name required for {instance_id}'

        form1 = ProfileForm(instance_id='form1')
        form2 = ProfileForm(instance_id='form2')

        # Each form should have its own error message
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Name required for form1')
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Name required for form2')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
