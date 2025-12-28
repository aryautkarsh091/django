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


class ChoicesEnumTemplateTests(SimpleTestCase):
    """
    Test that enumeration Choices classes can be used in templates.
    Since these classes are callable but require arguments, they should
    not be called by the template system (do_not_call_in_templates=True).
    """

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_textchoices_enum_member_comparison(self):
        """Test that we can compare enum members in templates."""
        class Student:
            year_in_school = YearInSchool.FRESHMAN

        student = Student()
        c = Context({'student': student, 'YearInSchool': YearInSchool})

        # We should be able to access enum members for comparison
        t = self.engine.from_string(
            '{% if student.year_in_school == YearInSchool.FRESHMAN %}yes{% else %}no{% endif %}'
        )
        self.assertEqual(t.render(c), 'yes')

        # Verify it returns 'no' when not equal
        student.year_in_school = YearInSchool.SOPHOMORE
        self.assertEqual(t.render(c), 'no')

    def test_integerchoices_enum_member_comparison(self):
        """Test that we can compare IntegerChoices enum members in templates."""
        class Card:
            suit = Suit.HEART

        card = Card()
        c = Context({'card': card, 'Suit': Suit})

        t = self.engine.from_string(
            '{% if card.suit == Suit.HEART %}yes{% else %}no{% endif %}'
        )
        self.assertEqual(t.render(c), 'yes')

        card.suit = Suit.SPADE
        self.assertEqual(t.render(c), 'no')

    def test_choices_class_not_called(self):
        """
        Test that Choices classes are not called in templates.
        If they were called, it would raise TypeError because
        the required 'value' argument is missing.
        """
        c = Context({'YearInSchool': YearInSchool, 'Suit': Suit})

        # These should not raise TypeError
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        self.assertEqual(t.render(c), 'FR')

        t = self.engine.from_string('{{ Suit.HEART }}')
        self.assertEqual(t.render(c), '3')

    def test_choices_enum_members_accessible(self):
        """Test that we can access enum members through the class in templates."""
        c = Context({'YearInSchool': YearInSchool})

        # Access the enum member
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        # Should render the value, not call anything
        self.assertEqual(t.render(c), 'FR')

        t = self.engine.from_string('{{ YearInSchool.SOPHOMORE }}')
        self.assertEqual(t.render(c), 'SO')

    def test_choices_enum_properties_accessible(self):
        """Test that we can access properties of enum members in templates."""
        c = Context({'YearInSchool': YearInSchool})

        # Access the label property
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(t.render(c), 'Freshman')

        # Access the value property
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.value }}')
        self.assertEqual(t.render(c), 'FR')

    def test_choices_class_properties_accessible(self):
        """Test that we can access class properties like choices, values, etc."""
        c = Context({'YearInSchool': YearInSchool})

        # Access the names property
        t = self.engine.from_string('{{ YearInSchool.names }}')
        result = t.render(c)
        self.assertIn('FRESHMAN', result)
        self.assertIn('SOPHOMORE', result)

    def test_multiple_enum_comparisons(self):
        """Test multiple enum comparisons in a single template."""
        class Student:
            year_in_school = YearInSchool.JUNIOR

        student = Student()
        c = Context({'student': student, 'YearInSchool': YearInSchool})

        t = self.engine.from_string('''
            {% if student.year_in_school == YearInSchool.FRESHMAN %}
                Freshman
            {% elif student.year_in_school == YearInSchool.SOPHOMORE %}
                Sophomore
            {% elif student.year_in_school == YearInSchool.JUNIOR %}
                Junior
            {% else %}
                Senior
            {% endif %}
        ''')
        result = t.render(c).strip()
        self.assertIn('Junior', result)
