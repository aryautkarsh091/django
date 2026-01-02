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
        """Test that deepcopy properly copies error_messages dictionary."""
        # Create a field with custom error messages
        field1 = CharField(error_messages={'required': 'Custom required message'})

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify they are not the same object
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Verify the values are the same initially
        self.assertEqual(field1.error_messages['required'], 'Custom required message')
        self.assertEqual(field2.error_messages['required'], 'Custom required message')

        # Modify field2's error messages
        field2.error_messages['required'] = 'Modified message'

        # Verify field1's error messages are not affected
        self.assertEqual(field1.error_messages['required'], 'Custom required message')
        self.assertEqual(field2.error_messages['required'], 'Modified message')

    def test_form_field_error_messages_isolation(self):
        """Test that form instances have isolated error messages."""
        class ProfileForm(Form):
            username = CharField()

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Dynamically modify error messages (common pattern)
                self.fields['username'].error_messages['required'] = 'Username is required!'

        # Create two form instances
        form1 = ProfileForm()
        form2 = ProfileForm()

        # Modify form2's error messages
        form2.fields['username'].error_messages['required'] = 'Please enter username!'

        # Verify form1's error messages are not affected
        self.assertEqual(form1.fields['username'].error_messages['required'], 'Username is required!')
        self.assertEqual(form2.fields['username'].error_messages['required'], 'Please enter username!')

    def test_field_subclass_deepcopy_copies_error_messages(self):
        """Test that deepcopy works for field subclasses that override __deepcopy__."""
        # ChoiceField overrides __deepcopy__, so let's test it too
        field1 = ChoiceField(
            choices=[('a', 'A'), ('b', 'B')],
            error_messages={'required': 'Custom choice required'}
        )

        # Deep copy the field
        field2 = copy.deepcopy(field1)

        # Verify they are not the same object
        self.assertIsNot(field1.error_messages, field2.error_messages)

        # Modify field2's error messages
        field2.error_messages['required'] = 'Modified choice message'

        # Verify field1's error messages are not affected
        self.assertEqual(field1.error_messages['required'], 'Custom choice required')
        self.assertEqual(field2.error_messages['required'], 'Modified choice message')


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
