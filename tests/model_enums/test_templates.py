from django.db import models
from django.template import Context, Engine
from django.test import SimpleTestCase


class YearInSchool(models.TextChoices):
    FRESHMAN = 'FR', 'Freshman'
    SOPHOMORE = 'SO', 'Sophomore'
    JUNIOR = 'JR', 'Junior'
    SENIOR = 'SR', 'Senior'
    GRADUATE = 'GR', 'Graduate'


class Vehicle(models.IntegerChoices):
    CAR = 1, 'Carriage'
    TRUCK = 2
    JET_SKI = 3


class Student:
    """Mock model instance for testing."""
    def __init__(self, year_in_school):
        self.year_in_school = year_in_school


class TemplateTests(SimpleTestCase):
    """Tests for using Choices enums in Django templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_choices_class_not_called_in_templates(self):
        """
        Test that Choices classes are not called in templates due to
        do_not_call_in_templates attribute.
        """
        student = Student(YearInSchool.FRESHMAN)
        context = Context({'student': student, 'YearInSchool': YearInSchool})

        # This should work now - comparing enum member with enum class member
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}success{% endif %}'
        )
        self.assertEqual(template.render(context), 'success')

    def test_choices_member_comparison_in_templates(self):
        """Test that enum members can be compared in templates."""
        student = Student(YearInSchool.SOPHOMORE)
        context = Context({'student': student, 'YearInSchool': YearInSchool})

        # Test that FRESHMAN doesn't match
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}freshman{% else %}other{% endif %}'
        )
        self.assertEqual(template.render(context), 'other')

        # Test that SOPHOMORE matches
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.SOPHOMORE %}sophomore{% endif %}'
        )
        self.assertEqual(template.render(context), 'sophomore')

    def test_integer_choices_in_templates(self):
        """Test that IntegerChoices work in templates."""
        context = Context({'vehicle': Vehicle.CAR, 'Vehicle': Vehicle})

        template = self.engine.from_string(
            '{% if vehicle == Vehicle.CAR %}car{% endif %}'
        )
        self.assertEqual(template.render(context), 'car')

    def test_choices_attributes_accessible_in_templates(self):
        """Test that Choices class attributes are accessible in templates."""
        context = Context({'YearInSchool': YearInSchool})

        # Test accessing enum member
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        self.assertEqual(template.render(context), 'FR')

        # Test accessing label through member
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(template.render(context), 'Freshman')

        # Test accessing value through member
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN.value }}')
        self.assertEqual(template.render(context), 'FR')

    def test_choices_not_invoked_without_arguments(self):
        """
        Test that Choices classes don't get invoked when accessed in templates,
        which would fail since they require a value argument.
        """
        context = Context({'YearInSchool': YearInSchool})

        # Accessing the class itself should not call it (which would raise TypeError)
        # Instead, it should allow access to class members
        template = self.engine.from_string('{{ YearInSchool.SENIOR.value }}')
        self.assertEqual(template.render(context), 'SR')

    def test_multiple_choices_comparisons(self):
        """Test multiple enum comparisons in the same template."""
        student = Student(YearInSchool.JUNIOR)
        context = Context({'student': student, 'YearInSchool': YearInSchool})

        template = self.engine.from_string('''
        {% if student.year_in_school == YearInSchool.FRESHMAN %}
            freshman
        {% elif student.year_in_school == YearInSchool.SOPHOMORE %}
            sophomore
        {% elif student.year_in_school == YearInSchool.JUNIOR %}
            junior
        {% elif student.year_in_school == YearInSchool.SENIOR %}
            senior
        {% else %}
            graduate
        {% endif %}
        ''')
        # Strip whitespace for comparison
        result = template.render(context).strip()
        self.assertEqual(result, 'junior')

    def test_choices_iteration_in_templates(self):
        """Test that Choices can be iterated in templates."""
        context = Context({'YearInSchool': YearInSchool})

        template = self.engine.from_string(
            '{% for choice in YearInSchool %}{{ choice.value }},{% endfor %}'
        )
        result = template.render(context)
        self.assertEqual(result, 'FR,SO,JR,SR,GR,')
