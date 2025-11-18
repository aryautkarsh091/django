from unittest import TestCase

from django.db import models
from django.template import Context, Engine


class ChoicesTemplateTests(TestCase):
    """Tests for enumeration Choices classes in templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_textchoices_enum_member_access_in_template(self):
        """Test that TextChoices enum members are accessible in templates."""
        class YearInSchool(models.TextChoices):
            FRESHMAN = 'FR', 'Freshman'
            SOPHOMORE = 'SO', 'Sophomore'
            JUNIOR = 'JR', 'Junior'
            SENIOR = 'SR', 'Senior'

        # Create a mock student object
        class Student:
            def __init__(self, year):
                self.year_in_school = year

        student = Student(YearInSchool.FRESHMAN)
        c = Context({'student': student, 'YearInSchool': YearInSchool})

        # Test comparison with enum member
        t = self.engine.from_string('{% if student.year_in_school == YearInSchool.FRESHMAN %}freshman{% endif %}')
        self.assertEqual(t.render(c), 'freshman')

        # Test that non-matching comparison works
        t = self.engine.from_string('{% if student.year_in_school == YearInSchool.SOPHOMORE %}sophomore{% else %}not sophomore{% endif %}')
        self.assertEqual(t.render(c), 'not sophomore')

    def test_integerchoices_enum_member_access_in_template(self):
        """Test that IntegerChoices enum members are accessible in templates."""
        class Priority(models.IntegerChoices):
            LOW = 1, 'Low'
            MEDIUM = 2, 'Medium'
            HIGH = 3, 'High'

        class Task:
            def __init__(self, priority):
                self.priority = priority

        task = Task(Priority.HIGH)
        c = Context({'task': task, 'Priority': Priority})

        # Test comparison with enum member
        t = self.engine.from_string('{% if task.priority == Priority.HIGH %}high priority{% endif %}')
        self.assertEqual(t.render(c), 'high priority')

        # Test that non-matching comparison works
        t = self.engine.from_string('{% if task.priority == Priority.LOW %}low{% else %}not low{% endif %}')
        self.assertEqual(t.render(c), 'not low')

    def test_choices_not_called_in_templates(self):
        """Test that Choices classes are not called when accessed in templates."""
        class Status(models.TextChoices):
            DRAFT = 'DR', 'Draft'
            PUBLISHED = 'PB', 'Published'

        # Verify that the class has do_not_call_in_templates attribute
        self.assertTrue(hasattr(Status, 'do_not_call_in_templates'))
        self.assertTrue(Status.do_not_call_in_templates)

        c = Context({'Status': Status})

        # Access an enum member attribute - should not raise an error
        t = self.engine.from_string('{{ Status.DRAFT.value }}')
        self.assertEqual(t.render(c), 'DR')

        # Access enum member label
        t = self.engine.from_string('{{ Status.DRAFT.label }}')
        self.assertEqual(t.render(c), 'Draft')

    def test_choices_class_properties_accessible(self):
        """Test that Choices class properties like choices, labels, values are accessible."""
        class Color(models.TextChoices):
            RED = 'R', 'Red'
            GREEN = 'G', 'Green'
            BLUE = 'B', 'Blue'

        c = Context({'Color': Color})

        # Test accessing class properties
        t = self.engine.from_string('{% for name in Color.names %}{{ name }},{% endfor %}')
        self.assertEqual(t.render(c), 'RED,GREEN,BLUE,')

        # Test accessing values
        t = self.engine.from_string('{% for value, label in Color.choices %}{{ label }},{% endfor %}')
        self.assertEqual(t.render(c), 'Red,Green,Blue,')

    def test_enum_in_conditional_expression(self):
        """Test that enums work properly in complex conditional expressions."""
        class Status(models.IntegerChoices):
            PENDING = 1
            APPROVED = 2
            REJECTED = 3

        class Request:
            def __init__(self, status):
                self.status = status

        request = Request(Status.APPROVED)
        c = Context({'request': request, 'Status': Status})

        # Test OR condition
        t = self.engine.from_string(
            '{% if request.status == Status.APPROVED or request.status == Status.PENDING %}'
            'active{% else %}inactive{% endif %}'
        )
        self.assertEqual(t.render(c), 'active')

        # Test AND condition
        t = self.engine.from_string(
            '{% if request.status == Status.APPROVED and request.status != Status.REJECTED %}'
            'valid{% endif %}'
        )
        self.assertEqual(t.render(c), 'valid')

    def test_base_choices_class_has_do_not_call(self):
        """Test that the base Choices class has do_not_call_in_templates."""
        self.assertTrue(hasattr(models.Choices, 'do_not_call_in_templates'))
        self.assertTrue(models.Choices.do_not_call_in_templates)

    def test_integerchoices_inherits_do_not_call(self):
        """Test that IntegerChoices inherits do_not_call_in_templates."""
        class Priority(models.IntegerChoices):
            LOW = 1
            HIGH = 2

        self.assertTrue(hasattr(Priority, 'do_not_call_in_templates'))
        self.assertTrue(Priority.do_not_call_in_templates)

    def test_textchoices_inherits_do_not_call(self):
        """Test that TextChoices inherits do_not_call_in_templates."""
        class Status(models.TextChoices):
            ACTIVE = 'A'
            INACTIVE = 'I'

        self.assertTrue(hasattr(Status, 'do_not_call_in_templates'))
        self.assertTrue(Status.do_not_call_in_templates)
