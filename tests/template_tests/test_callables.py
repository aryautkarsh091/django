from unittest import TestCase

from django.db import models
from django.template import Context, Engine


class CallableVariablesTests(TestCase):

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_callable(self):

        class Doodad:
            def __init__(self, value):
                self.num_calls = 0
                self.value = value

            def __call__(self):
                self.num_calls += 1
                return {"the_value": self.value}

        my_doodad = Doodad(42)
        c = Context({"my_doodad": my_doodad})

        # We can't access ``my_doodad.value`` in the template, because
        # ``my_doodad.__call__`` will be invoked first, yielding a dictionary
        # without a key ``value``.
        t = self.engine.from_string('{{ my_doodad.value }}')
        self.assertEqual(t.render(c), '')

        # We can confirm that the doodad has been called
        self.assertEqual(my_doodad.num_calls, 1)

        # But we can access keys on the dict that's returned
        # by ``__call__``, instead.
        t = self.engine.from_string('{{ my_doodad.the_value }}')
        self.assertEqual(t.render(c), '42')
        self.assertEqual(my_doodad.num_calls, 2)

    def test_alters_data(self):

        class Doodad:
            alters_data = True

            def __init__(self, value):
                self.num_calls = 0
                self.value = value

            def __call__(self):
                self.num_calls += 1
                return {"the_value": self.value}

        my_doodad = Doodad(42)
        c = Context({"my_doodad": my_doodad})

        # Since ``my_doodad.alters_data`` is True, the template system will not
        # try to call our doodad but will use string_if_invalid
        t = self.engine.from_string('{{ my_doodad.value }}')
        self.assertEqual(t.render(c), '')
        t = self.engine.from_string('{{ my_doodad.the_value }}')
        self.assertEqual(t.render(c), '')

        # Double-check that the object was really never called during the
        # template rendering.
        self.assertEqual(my_doodad.num_calls, 0)

    def test_do_not_call(self):

        class Doodad:
            do_not_call_in_templates = True

            def __init__(self, value):
                self.num_calls = 0
                self.value = value

            def __call__(self):
                self.num_calls += 1
                return {"the_value": self.value}

        my_doodad = Doodad(42)
        c = Context({"my_doodad": my_doodad})

        # Since ``my_doodad.do_not_call_in_templates`` is True, the template
        # system will not try to call our doodad.  We can access its attributes
        # as normal, and we don't have access to the dict that it returns when
        # called.
        t = self.engine.from_string('{{ my_doodad.value }}')
        self.assertEqual(t.render(c), '42')
        t = self.engine.from_string('{{ my_doodad.the_value }}')
        self.assertEqual(t.render(c), '')

        # Double-check that the object was really never called during the
        # template rendering.
        self.assertEqual(my_doodad.num_calls, 0)

    def test_do_not_call_and_alters_data(self):
        # If we combine ``alters_data`` and ``do_not_call_in_templates``, the
        # ``alters_data`` attribute will not make any difference in the
        # template system's behavior.

        class Doodad:
            do_not_call_in_templates = True
            alters_data = True

            def __init__(self, value):
                self.num_calls = 0
                self.value = value

            def __call__(self):
                self.num_calls += 1
                return {"the_value": self.value}

        my_doodad = Doodad(42)
        c = Context({"my_doodad": my_doodad})

        t = self.engine.from_string('{{ my_doodad.value }}')
        self.assertEqual(t.render(c), '42')
        t = self.engine.from_string('{{ my_doodad.the_value }}')
        self.assertEqual(t.render(c), '')

        # Double-check that the object was really never called during the
        # template rendering.
        self.assertEqual(my_doodad.num_calls, 0)

class ChoicesCallableTests(TestCase):
    """Test that Choices enums are not called in templates."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        super().setUpClass()

    def test_choices_not_called_in_templates(self):
        """Test that Choices classes have do_not_call_in_templates attribute."""
        class YearInSchool(models.TextChoices):
            FRESHMAN = 'FR', 'Freshman'
            SOPHOMORE = 'SO', 'Sophomore'
            JUNIOR = 'JR', 'Junior'
            SENIOR = 'SR', 'Senior'

        # Verify the attribute is set on the class
        self.assertTrue(getattr(YearInSchool, 'do_not_call_in_templates', False))

    def test_textchoices_members_accessible_in_templates(self):
        """Test that TextChoices enum members can be accessed in templates."""
        class YearInSchool(models.TextChoices):
            FRESHMAN = 'FR', 'Freshman'
            SOPHOMORE = 'SO', 'Sophomore'
            JUNIOR = 'JR', 'Junior'
            SENIOR = 'SR', 'Senior'

        c = Context({'YearInSchool': YearInSchool, 'year': YearInSchool.FRESHMAN})

        # Should be able to access enum members
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN }}')
        self.assertEqual(t.render(c), 'FR')

        # Should be able to use in comparisons
        t = self.engine.from_string('{% if year == YearInSchool.FRESHMAN %}match{% endif %}')
        self.assertEqual(t.render(c), 'match')

        t = self.engine.from_string('{% if year == YearInSchool.SOPHOMORE %}match{% else %}no match{% endif %}')
        self.assertEqual(t.render(c), 'no match')

    def test_integerchoices_members_accessible_in_templates(self):
        """Test that IntegerChoices enum members can be accessed in templates."""
        class Priority(models.IntegerChoices):
            LOW = 1, 'Low'
            MEDIUM = 2, 'Medium'
            HIGH = 3, 'High'

        c = Context({'Priority': Priority, 'priority': Priority.HIGH})

        # Should be able to access enum members
        t = self.engine.from_string('{{ Priority.HIGH }}')
        self.assertEqual(t.render(c), '3')

        # Should be able to use in comparisons
        t = self.engine.from_string('{% if priority == Priority.HIGH %}high priority{% endif %}')
        self.assertEqual(t.render(c), 'high priority')

        t = self.engine.from_string('{% if priority == Priority.LOW %}low{% else %}not low{% endif %}')
        self.assertEqual(t.render(c), 'not low')

    def test_choices_members_accessible_in_templates(self):
        """Test that base Choices enum members can be accessed in templates."""
        class Status(models.Choices):
            PENDING = 'P', 'Pending'
            APPROVED = 'A', 'Approved'
            REJECTED = 'R', 'Rejected'

        c = Context({'Status': Status, 'status': Status.APPROVED})

        # Should be able to access enum members
        # Note: base Choices without a type mixin renders as a tuple
        t = self.engine.from_string('{{ Status.APPROVED }}')
        self.assertIn('A', t.render(c))

        # Should be able to use in comparisons
        t = self.engine.from_string('{% if status == Status.APPROVED %}approved{% endif %}')
        self.assertEqual(t.render(c), 'approved')

    def test_choices_label_accessible_in_templates(self):
        """Test that Choices enum member labels can be accessed in templates."""
        class YearInSchool(models.TextChoices):
            FRESHMAN = 'FR', 'Freshman'
            SOPHOMORE = 'SO', 'Sophomore'

        c = Context({'YearInSchool': YearInSchool})

        # Should be able to access the label property
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.label }}')
        self.assertEqual(t.render(c), 'Freshman')

        # Should be able to access the value property
        t = self.engine.from_string('{{ YearInSchool.FRESHMAN.value }}')
        self.assertEqual(t.render(c), 'FR')
