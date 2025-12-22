"""
Test for the issue where TextChoices/IntegerChoices field values
have differing string representation between created and retrieved instances.
Regression test for ticket #XXXXX.
"""
from django.db import models
from django.test import TestCase

from .models import IntegerModel, Post


class MyTextChoice(models.TextChoices):
    FIRST_CHOICE = "first", "The first choice"
    SECOND_CHOICE = "second", "The second choice"


class MyIntChoice(models.IntegerChoices):
    ONE = 1, "First"
    TWO = 2, "Second"


class TextChoicesFieldTest(TestCase):
    """Test that TextChoices field values are plain strings, not enum members."""

    def test_created_object_str_value(self):
        """
        When an object is created with a TextChoices value, str() of the field
        should return the plain string value, not the enum member name.
        """
        p = Post.objects.create(title=MyTextChoice.FIRST_CHOICE, body="test")
        # The field should be a string
        self.assertIsInstance(p.title, str)
        # str() should return the value, not "MyTextChoice.FIRST_CHOICE"
        self.assertEqual(str(p.title), "first")
        # Direct comparison should also work
        self.assertEqual(p.title, "first")

    def test_retrieved_object_str_value(self):
        """
        When an object is retrieved from the database, str() of the field
        should return the plain string value, not the enum member name.
        """
        p = Post.objects.create(title=MyTextChoice.FIRST_CHOICE, body="test")
        p_from_db = Post.objects.get(pk=p.pk)

        # The field should be a string
        self.assertIsInstance(p_from_db.title, str)
        # str() should return the value, not "MyTextChoice.FIRST_CHOICE"
        self.assertEqual(str(p_from_db.title), "first")
        # Direct comparison should also work
        self.assertEqual(p_from_db.title, "first")

    def test_refreshed_object_str_value(self):
        """
        When an object is refreshed from the database, str() of the field
        should return the plain string value, not the enum member name.
        """
        p = Post.objects.create(title=MyTextChoice.FIRST_CHOICE, body="test")
        p.refresh_from_db()

        # The field should be a string
        self.assertIsInstance(p.title, str)
        # str() should return the value, not "MyTextChoice.FIRST_CHOICE"
        self.assertEqual(str(p.title), "first")
        # Direct comparison should also work
        self.assertEqual(p.title, "first")

    def test_consistency_between_created_and_retrieved(self):
        """
        The string representation should be consistent between created
        and retrieved instances.
        """
        p_created = Post.objects.create(title=MyTextChoice.FIRST_CHOICE, body="test")
        p_retrieved = Post.objects.get(pk=p_created.pk)

        # Both should have the same string representation
        self.assertEqual(str(p_created.title), str(p_retrieved.title))
        self.assertEqual(str(p_created.title), "first")
        self.assertEqual(str(p_retrieved.title), "first")


class IntegerChoicesFieldTest(TestCase):
    """Test that IntegerChoices field values are plain ints, not enum members."""

    def test_created_object_int_value(self):
        """
        When an object is created with an IntegerChoices value, the field
        should be a plain integer, not an enum member.
        """
        obj = IntegerModel.objects.create(value=MyIntChoice.ONE)
        # The field should be an integer
        self.assertIsInstance(obj.value, int)
        # Should equal the integer value, not the enum member
        self.assertEqual(obj.value, 1)
        # type() should return int, not the enum type
        self.assertEqual(type(obj.value), int)

    def test_retrieved_object_int_value(self):
        """
        When an object is retrieved from the database, the field
        should be a plain integer, not an enum member.
        """
        obj = IntegerModel.objects.create(value=MyIntChoice.ONE)
        obj_from_db = IntegerModel.objects.get(pk=obj.pk)

        # The field should be an integer
        self.assertIsInstance(obj_from_db.value, int)
        # Should equal the integer value, not the enum member
        self.assertEqual(obj_from_db.value, 1)
        # type() should return int, not the enum type
        self.assertEqual(type(obj_from_db.value), int)

    def test_refreshed_object_int_value(self):
        """
        When an object is refreshed from the database, the field
        should be a plain integer, not an enum member.
        """
        obj = IntegerModel.objects.create(value=MyIntChoice.ONE)
        obj.refresh_from_db()

        # The field should be an integer
        self.assertIsInstance(obj.value, int)
        # Should equal the integer value, not the enum member
        self.assertEqual(obj.value, 1)
        # type() should return int, not the enum type
        self.assertEqual(type(obj.value), int)

    def test_consistency_between_created_and_retrieved(self):
        """
        The value and type should be consistent between created
        and retrieved instances.
        """
        obj_created = IntegerModel.objects.create(value=MyIntChoice.ONE)
        obj_retrieved = IntegerModel.objects.get(pk=obj_created.pk)

        # Both should have the same value and type
        self.assertEqual(obj_created.value, obj_retrieved.value)
        self.assertEqual(type(obj_created.value), type(obj_retrieved.value))
        self.assertEqual(obj_created.value, 1)
        self.assertEqual(obj_retrieved.value, 1)
        self.assertEqual(type(obj_created.value), int)
        self.assertEqual(type(obj_retrieved.value), int)
