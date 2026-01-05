from django.db import models
from django.template import Context, Engine
from django.test import SimpleTestCase


class YearInSchool(models.TextChoices):
    FRESHMAN = 'FR', 'Freshman'
    SOPHOMORE = 'SO', 'Sophomore'
    JUNIOR = 'JR', 'Junior'
    SENIOR = 'SR', 'Senior'


class Suit(models.IntegerChoices):
    DIAMOND = 1, 'Diamond'
    SPADE = 2, 'Spade'
    HEART = 3, 'Heart'
    CLUB = 4, 'Club'


class ChoicesTemplateTests(SimpleTestCase):
    """Tests for using Choices enums in templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_choices_class_not_called_in_template(self):
        """
        Choices classes should not be called in templates, allowing access
        to their members.
        """
        c = Context({'YearInSchool': YearInSchool})
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        # Should render the enum member's string representation
        self.assertEqual(t.render(c), 'FR')

    def test_choices_comparison_in_template(self):
        """
        Choices members should be comparable in template conditionals.
        """
        class Student:
            def __init__(self, year):
                self.year_in_school = year

        student = Student(YearInSchool.FRESHMAN)
        c = Context({'student': student, 'YearInSchool': YearInSchool})
        t = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}freshman{% endif %}'
        )
        self.assertEqual(t.render(c), 'freshman')

    def test_choices_member_access_in_template(self):
        """
        Choices class members should be accessible in templates.
        """
        c = Context({'YearInSchool': YearInSchool})
        t = self.engine.from_string('{{ YearInSchool.SOPHOMORE }}')
        self.assertEqual(t.render(c), 'SO')

    def test_integer_choices_in_template(self):
        """
        IntegerChoices should work in templates.
        """
        c = Context({'Suit': Suit})
        t = self.engine.from_string('{{ Suit.DIAMOND }}')
        self.assertEqual(t.render(c), '1')

    def test_integer_choices_comparison_in_template(self):
        """
        IntegerChoices members should be comparable in template conditionals.
        """
        class Card:
            def __init__(self, suit):
                self.suit = suit

        card = Card(Suit.HEART)
        c = Context({'card': card, 'Suit': Suit})
        t = self.engine.from_string(
            '{% if card.suit == Suit.HEART %}heart{% endif %}'
        )
        self.assertEqual(t.render(c), 'heart')

    def test_choices_properties_accessible(self):
        """
        Choices class properties like .choices, .labels, .values should be
        accessible in templates.
        """
        c = Context({'YearInSchool': YearInSchool})
        # Test accessing the choices property
        t = self.engine.from_string('{{ YearInSchool.choices }}')
        result = t.render(c)
        self.assertIn('FR', result)
        self.assertIn('Freshman', result)

    def test_choices_member_label_accessible(self):
        """
        Individual enum member labels should be accessible in templates.
        """
        c = Context({'year': YearInSchool.FRESHMAN})
        t = self.engine.from_string('{{ year.label }}')
        self.assertEqual(t.render(c), 'Freshman')

    def test_choices_member_value_accessible(self):
        """
        Individual enum member values should be accessible in templates.
        """
        c = Context({'year': YearInSchool.FRESHMAN})
        t = self.engine.from_string('{{ year.value }}')
        self.assertEqual(t.render(c), 'FR')
