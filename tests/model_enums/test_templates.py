from django.db import models
from django.template import Context, Engine
from django.test import SimpleTestCase
from django.utils.translation import gettext_lazy as _


class YearInSchool(models.TextChoices):
    FRESHMAN = 'FR', _('Freshman')
    SOPHOMORE = 'SO', _('Sophomore')
    JUNIOR = 'JR', _('Junior')
    SENIOR = 'SR', _('Senior')
    GRADUATE = 'GR', _('Graduate')


class Suit(models.IntegerChoices):
    DIAMOND = 1, _('Diamond')
    SPADE = 2, _('Spade')
    HEART = 3, _('Heart')
    CLUB = 4, _('Club')


class Gender(models.TextChoices):
    MALE = 'M'
    FEMALE = 'F'
    NOT_SPECIFIED = 'X'


class Vehicle(models.IntegerChoices):
    CAR = 1, 'Carriage'
    TRUCK = 2
    JET_SKI = 3


class Student:
    """Mock model instance for testing."""
    def __init__(self, year_in_school):
        self.year_in_school = year_in_school


class Card:
    """Mock model instance for testing."""
    def __init__(self, suit):
        self.suit = suit


class EnumTemplateTests(SimpleTestCase):
    """Tests for using enumeration types in Django templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_textchoices_enum_in_template_comparison(self):
        """Test that TextChoices enums can be used in template comparisons."""
        student = Student(year_in_school=YearInSchool.FRESHMAN)
        context = Context({
            'student': student,
            'YearInSchool': YearInSchool,
        })

        # Test equality comparison
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}freshman{% endif %}'
        )
        self.assertEqual(template.render(context), 'freshman')

        # Test inequality comparison
        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.SOPHOMORE %}sophomore{% else %}not sophomore{% endif %}'
        )
        self.assertEqual(template.render(context), 'not sophomore')

    def test_integerchoices_enum_in_template_comparison(self):
        """Test that IntegerChoices enums can be used in template comparisons."""
        card = Card(suit=Suit.DIAMOND)
        context = Context({
            'card': card,
            'Suit': Suit,
        })

        # Test equality comparison
        template = self.engine.from_string(
            '{% if card.suit == Suit.DIAMOND %}diamond{% endif %}'
        )
        self.assertEqual(template.render(context), 'diamond')

        # Test inequality comparison
        template = self.engine.from_string(
            '{% if card.suit == Suit.SPADE %}spade{% else %}not spade{% endif %}'
        )
        self.assertEqual(template.render(context), 'not spade')

    def test_enum_class_not_called_in_templates(self):
        """Test that enum classes are not called when accessed in templates."""
        context = Context({
            'YearInSchool': YearInSchool,
            'Suit': Suit,
        })

        # Accessing the enum class should work without calling it
        template = self.engine.from_string(
            '{% if YearInSchool.FRESHMAN %}has freshman{% endif %}'
        )
        self.assertEqual(template.render(context), 'has freshman')

        template = self.engine.from_string(
            '{% if Suit.DIAMOND %}has diamond{% endif %}'
        )
        self.assertEqual(template.render(context), 'has diamond')

    def test_enum_member_access_in_templates(self):
        """Test that enum members can be accessed from the class in templates."""
        context = Context({
            'YearInSchool': YearInSchool,
            'Suit': Suit,
            'Gender': Gender,
            'Vehicle': Vehicle,
        })

        # Test accessing member values
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN.value }}')
        self.assertEqual(template.render(context), 'FR')

        template = self.engine.from_string('{{ Suit.DIAMOND.value }}')
        self.assertEqual(template.render(context), '1')

        template = self.engine.from_string('{{ Gender.MALE.value }}')
        self.assertEqual(template.render(context), 'M')

        template = self.engine.from_string('{{ Vehicle.CAR.value }}')
        self.assertEqual(template.render(context), '1')

    def test_enum_member_label_access_in_templates(self):
        """Test that enum member labels can be accessed in templates."""
        context = Context({
            'YearInSchool': YearInSchool,
            'Suit': Suit,
        })

        # Test accessing member labels
        template = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(template.render(context), 'Freshman')

        template = self.engine.from_string('{{ Suit.DIAMOND.label }}')
        self.assertEqual(template.render(context), 'Diamond')

    def test_enum_in_if_tag_with_multiple_conditions(self):
        """Test enums in if tags with multiple conditions."""
        student = Student(year_in_school=YearInSchool.FRESHMAN)
        context = Context({
            'student': student,
            'YearInSchool': YearInSchool,
            'is_active': True,
        })

        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN and is_active %}'
            'active freshman'
            '{% endif %}'
        )
        self.assertEqual(template.render(context), 'active freshman')

    def test_enum_in_elif_tag(self):
        """Test enums in elif tags."""
        student = Student(year_in_school=YearInSchool.SOPHOMORE)
        context = Context({
            'student': student,
            'YearInSchool': YearInSchool,
        })

        template = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}'
            'freshman'
            '{% elif student.year_in_school == YearInSchool.SOPHOMORE %}'
            'sophomore'
            '{% else %}'
            'other'
            '{% endif %}'
        )
        self.assertEqual(template.render(context), 'sophomore')

    def test_enum_do_not_call_in_templates_attribute(self):
        """Test that Choices classes have do_not_call_in_templates attribute."""
        self.assertTrue(hasattr(YearInSchool, 'do_not_call_in_templates'))
        self.assertTrue(YearInSchool.do_not_call_in_templates)

        self.assertTrue(hasattr(Suit, 'do_not_call_in_templates'))
        self.assertTrue(Suit.do_not_call_in_templates)

        self.assertTrue(hasattr(Gender, 'do_not_call_in_templates'))
        self.assertTrue(Gender.do_not_call_in_templates)

        self.assertTrue(hasattr(Vehicle, 'do_not_call_in_templates'))
        self.assertTrue(Vehicle.do_not_call_in_templates)
