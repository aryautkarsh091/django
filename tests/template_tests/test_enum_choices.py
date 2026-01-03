from django.db import models
from django.template import Context, Engine
from django.test import SimpleTestCase


class YearInSchool(models.TextChoices):
    FRESHMAN = 'FR', 'Freshman'
    SOPHOMORE = 'SO', 'Sophomore'
    JUNIOR = 'JR', 'Junior'
    SENIOR = 'SR', 'Senior'


class Grade(models.IntegerChoices):
    A = 1, 'A'
    B = 2, 'B'
    C = 3, 'C'


class Student:
    def __init__(self, year_in_school, grade):
        self.year_in_school = year_in_school
        self.grade = grade


class EnumChoicesInTemplatesTests(SimpleTestCase):
    """Test that enumeration types can be used in templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_textchoices_comparison_in_template(self):
        """Test that TextChoices can be compared in templates."""
        student = Student(YearInSchool.FRESHMAN, None)
        c = Context({
            'student': student,
            'YearInSchool': YearInSchool,
        })

        # Test equality comparison
        t = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}match{% endif %}'
        )
        self.assertEqual(t.render(c), 'match')

        # Test inequality comparison
        t = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.SOPHOMORE %}match{% else %}no match{% endif %}'
        )
        self.assertEqual(t.render(c), 'no match')

    def test_integerchoices_comparison_in_template(self):
        """Test that IntegerChoices can be compared in templates."""
        student = Student(None, Grade.A)
        c = Context({
            'student': student,
            'Grade': Grade,
        })

        # Test equality comparison
        t = self.engine.from_string(
            '{% if student.grade == Grade.A %}match{% endif %}'
        )
        self.assertEqual(t.render(c), 'match')

        # Test inequality comparison
        t = self.engine.from_string(
            '{% if student.grade == Grade.B %}match{% else %}no match{% endif %}'
        )
        self.assertEqual(t.render(c), 'no match')

    def test_choices_member_access_in_template(self):
        """Test that Choices class members are accessible in templates."""
        c = Context({'YearInSchool': YearInSchool})

        # Access a member
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        # Should render the value, not call the class
        self.assertEqual(t.render(c), 'FR')

        # Access label property
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(t.render(c), 'Freshman')

    def test_choices_not_called(self):
        """Test that Choices classes are not called in templates."""
        c = Context({'YearInSchool': YearInSchool})

        # Trying to access the class directly should not cause an error
        # (it should not try to call YearInSchool())
        t = self.engine.from_string('{{ YearInSchool }}')
        # The result will be the string representation of the class
        result = t.render(c)
        self.assertIn('YearInSchool', result)

    def test_do_not_call_in_templates_attribute(self):
        """Test that Choices classes have do_not_call_in_templates set."""
        self.assertTrue(hasattr(YearInSchool, 'do_not_call_in_templates'))
        self.assertTrue(getattr(YearInSchool, 'do_not_call_in_templates'))
        self.assertTrue(hasattr(Grade, 'do_not_call_in_templates'))
        self.assertTrue(getattr(Grade, 'do_not_call_in_templates'))
