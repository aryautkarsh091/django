from django.db import models
from django.template import Context, Engine
from django.test import SimpleTestCase


class YearInSchool(models.TextChoices):
    FRESHMAN = 'FR', 'Freshman'
    SOPHOMORE = 'SO', 'Sophomore'
    JUNIOR = 'JR', 'Junior'
    SENIOR = 'SR', 'Senior'


class Priority(models.IntegerChoices):
    LOW = 1, 'Low'
    MEDIUM = 2, 'Medium'
    HIGH = 3, 'High'


class ChoicesTemplateTests(SimpleTestCase):
    """Tests for using Choices enums in Django templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_textchoices_not_called_in_templates(self):
        """
        Test that TextChoices classes are not called in templates due to
        do_not_call_in_templates attribute.
        """
        # Create a context with an enum class (not an instance)
        c = Context({'YearInSchool': YearInSchool})

        # Access class attributes like FRESHMAN
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        # Should render the value 'FR'
        self.assertEqual(t.render(c), 'FR')

        # Access the value attribute
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.value }}')
        self.assertEqual(t.render(c), 'FR')

        # Access the label attribute
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(t.render(c), 'Freshman')

    def test_integerchoices_not_called_in_templates(self):
        """
        Test that IntegerChoices classes are not called in templates due to
        do_not_call_in_templates attribute.
        """
        # Create a context with an enum class (not an instance)
        c = Context({'Priority': Priority})

        # Access class attributes like HIGH
        t = self.engine.from_string('{{ Priority.HIGH }}')
        # Should render the value '3'
        self.assertEqual(t.render(c), '3')

        # Access the value attribute
        t = self.engine.from_string('{{ Priority.HIGH.value }}')
        self.assertEqual(t.render(c), '3')

        # Access the label attribute
        t = self.engine.from_string('{{ Priority.HIGH.label }}')
        self.assertEqual(t.render(c), 'High')

    def test_choices_comparison_in_templates(self):
        """
        Test that Choices can be used in template conditionals,
        which is the main use case from the bug report.
        """
        class Student:
            def __init__(self, year):
                self.year_in_school = year

        # Create a student with FRESHMAN status
        student = Student(YearInSchool.FRESHMAN)
        c = Context({'student': student, 'YearInSchool': YearInSchool})

        # Test equality comparison (the example from the bug report)
        t = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}'
            'Is Freshman'
            '{% else %}'
            'Not Freshman'
            '{% endif %}'
        )
        self.assertEqual(t.render(c), 'Is Freshman')

        # Test with a different value
        student.year_in_school = YearInSchool.SENIOR
        t = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}'
            'Is Freshman'
            '{% else %}'
            'Not Freshman'
            '{% endif %}'
        )
        self.assertEqual(t.render(c), 'Not Freshman')

    def test_choices_instance_in_templates(self):
        """
        Test that Choices instances (enum members) work in templates.
        """
        # Create a context with an enum instance
        c = Context({'year': YearInSchool.SOPHOMORE})

        # The instance should render as its value when used directly
        t = self.engine.from_string('{{ year }}')
        self.assertEqual(t.render(c), 'SO')

        # Access the label
        t = self.engine.from_string('{{ year.label }}')
        self.assertEqual(t.render(c), 'Sophomore')

        # Access the value
        t = self.engine.from_string('{{ year.value }}')
        self.assertEqual(t.render(c), 'SO')

    def test_choices_class_properties_in_templates(self):
        """
        Test that Choices class properties are accessible in templates.
        """
        c = Context({'YearInSchool': YearInSchool})

        # Access names property
        t = self.engine.from_string('{{ YearInSchool.names }}')
        result = t.render(c)
        self.assertIn('FRESHMAN', result)
        self.assertIn('SOPHOMORE', result)

        # Access values property
        t = self.engine.from_string('{{ YearInSchool.values }}')
        result = t.render(c)
        self.assertIn('FR', result)
        self.assertIn('SO', result)

        # Access labels property
        t = self.engine.from_string('{{ YearInSchool.labels }}')
        result = t.render(c)
        self.assertIn('Freshman', result)
        self.assertIn('Sophomore', result)

    def test_has_do_not_call_in_templates_attribute(self):
        """
        Test that Choices classes have the do_not_call_in_templates attribute set.
        """
        self.assertTrue(hasattr(YearInSchool, 'do_not_call_in_templates'))
        self.assertTrue(YearInSchool.do_not_call_in_templates)
        self.assertTrue(hasattr(Priority, 'do_not_call_in_templates'))
        self.assertTrue(Priority.do_not_call_in_templates)
