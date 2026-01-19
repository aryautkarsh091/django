from django.db import models
from django.template import Context, Engine
from django.test import SimpleTestCase


class YearInSchool(models.TextChoices):
    FRESHMAN = 'FR', 'Freshman'
    SOPHOMORE = 'SO', 'Sophomore'
    JUNIOR = 'JR', 'Junior'
    SENIOR = 'SR', 'Senior'


class Vehicle(models.IntegerChoices):
    CAR = 1, 'Car'
    TRUCK = 2, 'Truck'
    MOTORCYCLE = 3, 'Motorcycle'


class Student:
    def __init__(self, year_in_school):
        self.year_in_school = year_in_school


class EnumChoicesTemplateTests(SimpleTestCase):
    """
    Test that enumeration types (Choices, IntegerChoices, TextChoices) can be
    used in Django templates without being called.
    """

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_textchoices_comparison_in_template(self):
        """Test that TextChoices can be compared in templates."""
        student = Student(YearInSchool.FRESHMAN)
        context = Context({
            'student': student,
            'YearInSchool': YearInSchool,
        })

        # Test equality comparison
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}yes{% else %}no{% endif %}'
        )
        self.assertEqual(template.render(context), 'yes')

        # Test inequality
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.SENIOR %}yes{% else %}no{% endif %}'
        )
        self.assertEqual(template.render(context), 'no')

    def test_integerchoices_comparison_in_template(self):
        """Test that IntegerChoices can be compared in templates."""
        context = Context({
            'vehicle_type': Vehicle.CAR,
            'Vehicle': Vehicle,
        })

        # Test equality comparison
        template = self.engine.from_string(
            '{% if vehicle_type == Vehicle.CAR %}yes{% else %}no{% endif %}'
        )
        self.assertEqual(template.render(context), 'yes')

        # Test inequality
        template = self.engine.from_string(
            '{% if vehicle_type == Vehicle.TRUCK %}yes{% else %}no{% endif %}'
        )
        self.assertEqual(template.render(context), 'no')

    def test_choices_access_members_in_template(self):
        """Test that Choices enum members can be accessed in templates."""
        context = Context({'YearInSchool': YearInSchool})

        # Access enum member
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        self.assertEqual(template.render(context), 'FR')

        # Access enum member value
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN.value }}')
        self.assertEqual(template.render(context), 'FR')

        # Access enum member label
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(template.render(context), 'Freshman')

    def test_choices_do_not_call_attribute(self):
        """Test that Choices class has do_not_call_in_templates attribute."""
        self.assertTrue(hasattr(models.Choices, 'do_not_call_in_templates'))
        self.assertTrue(models.Choices.do_not_call_in_templates)

    def test_integerchoices_inherits_do_not_call(self):
        """Test that IntegerChoices inherits do_not_call_in_templates."""
        self.assertTrue(hasattr(Vehicle, 'do_not_call_in_templates'))
        self.assertTrue(Vehicle.do_not_call_in_templates)

    def test_textchoices_inherits_do_not_call(self):
        """Test that TextChoices inherits do_not_call_in_templates."""
        self.assertTrue(hasattr(YearInSchool, 'do_not_call_in_templates'))
        self.assertTrue(YearInSchool.do_not_call_in_templates)

    def test_choices_not_called_in_template(self):
        """Test that Choices classes are not called when used in templates."""
        context = Context({'YearInSchool': YearInSchool})

        # Accessing the class itself should not cause a call
        # If it were called, it would raise TypeError due to missing required argument
        template = self.engine.from_string('{{ YearInSchool }}')
        result = template.render(context)
        # The class should be rendered as its string representation
        self.assertIn('YearInSchool', result)

    def test_multiple_enum_comparisons(self):
        """Test multiple enum comparisons in a single template."""
        student = Student(YearInSchool.JUNIOR)
        context = Context({
            'student': student,
            'YearInSchool': YearInSchool,
        })

        template = self.engine.from_string("""
            {% if student.year_in_school == YearInSchool.FRESHMAN %}
                Freshman
            {% elif student.year_in_school == YearInSchool.SOPHOMORE %}
                Sophomore
            {% elif student.year_in_school == YearInSchool.JUNIOR %}
                Junior
            {% elif student.year_in_school == YearInSchool.SENIOR %}
                Senior
            {% else %}
                Unknown
            {% endif %}
        """)
        result = template.render(context).strip()
        self.assertEqual(result, 'Junior')
