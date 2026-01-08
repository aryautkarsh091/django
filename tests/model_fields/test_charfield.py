from unittest import skipIf

from django.core.exceptions import ValidationError
from django.db import connection, models
from django.test import SimpleTestCase, TestCase

from .models import Post


class TestCharField(TestCase):

    def test_max_length_passed_to_formfield(self):
        """
        CharField passes its max_length attribute to form fields created using
        the formfield() method.
        """
        cf1 = models.CharField()
        cf2 = models.CharField(max_length=1234)
        self.assertIsNone(cf1.formfield().max_length)
        self.assertEqual(1234, cf2.formfield().max_length)

    def test_lookup_integer_in_charfield(self):
        self.assertEqual(Post.objects.filter(title=9).count(), 0)

    @skipIf(connection.vendor == 'mysql', 'Running on MySQL requires utf8mb4 encoding (#18392)')
    def test_emoji(self):
        p = Post.objects.create(title='Smile 😀', body='Whatever.')
        p.refresh_from_db()
        self.assertEqual(p.title, 'Smile 😀')

    def test_assignment_from_choice_enum(self):
        class Event(models.TextChoices):
            C = 'Carnival!'
            F = 'Festival!'

        p1 = Post.objects.create(title=Event.C, body=Event.F)
        p1.refresh_from_db()
        self.assertEqual(p1.title, 'Carnival!')
        self.assertEqual(p1.body, 'Festival!')
        self.assertEqual(p1.title, Event.C)
        self.assertEqual(p1.body, Event.F)
        p2 = Post.objects.get(title='Carnival!')
        self.assertEqual(p1, p2)
        self.assertEqual(p2.title, Event.C)

    def test_enum_value_type_when_retrieved_from_db(self):
        """
        When retrieving an enum-based choice field from the database,
        the value should be the plain value (str/int), not the enum member.
        """
        class MyChoice(models.TextChoices):
            FIRST = 'first', 'The first choice'
            SECOND = 'second', 'The second choice'

        # Create with enum value
        p1 = Post.objects.create(title=MyChoice.FIRST, body='test')

        # Immediately after create, before refresh, the instance still has the enum
        # This is expected because it wasn't yet loaded from the database
        # We can verify this by checking the instance's __dict__

        # After refresh_from_db(), should get plain string
        p1.refresh_from_db()
        self.assertIsInstance(p1.title, str)
        self.assertNotIsInstance(p1.title, models.TextChoices)
        self.assertEqual(p1.title, 'first')
        self.assertEqual(type(p1.title).__name__, 'str')

        # Query from database should give plain string
        p2 = Post.objects.get(id=p1.id)
        self.assertIsInstance(p2.title, str)
        self.assertNotIsInstance(p2.title, models.TextChoices)
        self.assertEqual(p2.title, 'first')
        self.assertEqual(type(p2.title).__name__, 'str')

        # Most importantly, str() representation should be the value, not the enum name
        self.assertEqual(str(p2.title), 'first')

    def test_enum_field_str_after_creation(self):
        """
        When you create an object with an enum value and access it immediately,
        str() should still return the value, not the enum member representation.
        This is the issue reported: str(MyChoice.FIRST_CHOICE) returns
        'MyChoice.FIRST_CHOICE' instead of 'first'.
        """
        class MyChoice(models.TextChoices):
            FIRST = 'first', 'The first choice'

        # Create with enum value
        p1 = Post.objects.create(title=MyChoice.FIRST, body='test')

        # The str() should return the value ('first'), not the enum name
        # This should work whether we use the enum directly or after fetching from db
        self.assertEqual(str(p1.title), 'first')
        self.assertNotEqual(str(p1.title), 'MyChoice.FIRST')


class ValidationTests(SimpleTestCase):

    class Choices(models.TextChoices):
        C = 'c', 'C'

    def test_charfield_raises_error_on_empty_string(self):
        f = models.CharField()
        with self.assertRaises(ValidationError):
            f.clean('', None)

    def test_charfield_cleans_empty_string_when_blank_true(self):
        f = models.CharField(blank=True)
        self.assertEqual('', f.clean('', None))

    def test_charfield_with_choices_cleans_valid_choice(self):
        f = models.CharField(max_length=1, choices=[('a', 'A'), ('b', 'B')])
        self.assertEqual('a', f.clean('a', None))

    def test_charfield_with_choices_raises_error_on_invalid_choice(self):
        f = models.CharField(choices=[('a', 'A'), ('b', 'B')])
        with self.assertRaises(ValidationError):
            f.clean('not a', None)

    def test_enum_choices_cleans_valid_string(self):
        f = models.CharField(choices=self.Choices.choices, max_length=1)
        self.assertEqual(f.clean('c', None), 'c')

    def test_enum_choices_invalid_input(self):
        f = models.CharField(choices=self.Choices.choices, max_length=1)
        with self.assertRaises(ValidationError):
            f.clean('a', None)

    def test_charfield_raises_error_on_empty_input(self):
        f = models.CharField(null=False)
        with self.assertRaises(ValidationError):
            f.clean(None, None)
