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
        Test that error_messages are deep copied when creating form instances,
        so that modifications to one form's error messages don't affect other forms.
        """
        class TestForm(Form):
            name = CharField(required=True)

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Simulate dynamically modifying error messages
                self.fields['name'].error_messages['required'] = 'Custom message for this instance'

        # Create two form instances
        form1 = TestForm()
        form2 = TestForm()

        # Modify error message on form2
        form2.fields['name'].error_messages['required'] = 'Different message for form2'

        # Each form should have its own error_messages
        self.assertEqual(form1.fields['name'].error_messages['required'], 'Custom message for this instance')
        self.assertEqual(form2.fields['name'].error_messages['required'], 'Different message for form2')

        # The error_messages dictionaries should be different objects
        self.assertIsNot(form1.fields['name'].error_messages, form2.fields['name'].error_messages)


class DisabledFieldTests(SimpleTestCase):
    def test_disabled_field_has_changed_always_false(self):
        disabled_field = Field(disabled=True)
        self.assertFalse(disabled_field.has_changed('x', 'y'))
