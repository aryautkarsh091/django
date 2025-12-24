"""
Tests for TextChoices/IntegerChoices field value type consistency.

This test verifies that enum values assigned to CharField and IntegerField
are converted to their underlying types (str/int) after save operations,
ensuring consistency between freshly created instances and instances
retrieved from the database.
"""
from django.db import models
from django.test import TestCase
from django.utils.translation import gettext_lazy as _

from .models import Post


class MyChoice(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice")
    SECOND_CHOICE = "second", _("The second choice")


class MyIntChoice(models.IntegerChoices):
    ONE = 1, _("Number one")
    TWO = 2, _("Number two")


class EnumFieldValueTest(TestCase):
    """Test that enum values are properly converted to their underlying types."""

    def test_textchoices_value_after_save(self):
        """
        Test that TextChoices enum values are converted to str after save.
        """
        # Create instance with enum value
        post = Post(title=MyChoice.FIRST_CHOICE, body="test")

        # Before save, the value might be an enum (this is expected)
        # After save, it should be a plain str
        post.save()

        # Verify the value is now a plain str, not an enum
        self.assertIsInstance(post.title, str)
        # Verify str() gives us the actual value, not the enum representation
        self.assertEqual(str(post.title), "first")
        # Verify the value compares equal to the enum
        self.assertEqual(post.title, MyChoice.FIRST_CHOICE)

    def test_textchoices_value_after_refresh(self):
        """
        Test that TextChoices values remain as str after refresh_from_db.
        """
        post = Post.objects.create(title=MyChoice.FIRST_CHOICE, body="test")
        post.refresh_from_db()

        # After refresh, value should be a plain str
        self.assertIsInstance(post.title, str)
        self.assertEqual(str(post.title), "first")
        self.assertEqual(post.title, MyChoice.FIRST_CHOICE)

    def test_textchoices_value_after_retrieve(self):
        """
        Test that TextChoices values are str when retrieved from database.
        """
        post = Post.objects.create(title=MyChoice.SECOND_CHOICE, body="test")

        # Retrieve from database
        retrieved = Post.objects.get(pk=post.pk)

        # Should be a plain str
        self.assertIsInstance(retrieved.title, str)
        self.assertEqual(str(retrieved.title), "second")
        self.assertEqual(retrieved.title, MyChoice.SECOND_CHOICE)

    def test_textchoices_consistency_after_save_and_retrieve(self):
        """
        Test that freshly saved instances and retrieved instances have
        consistent value types and string representations.
        """
        # Create and save
        post1 = Post(title=MyChoice.FIRST_CHOICE, body="test")
        post1.save()

        # Retrieve from database
        post2 = Post.objects.get(pk=post1.pk)

        # Both should have the same type
        self.assertEqual(type(post1.title), type(post2.title))
        # Both should give the same string representation
        self.assertEqual(str(post1.title), str(post2.title))
        # Both should equal the enum
        self.assertEqual(post1.title, MyChoice.FIRST_CHOICE)
        self.assertEqual(post2.title, MyChoice.FIRST_CHOICE)

    def test_textchoices_update_and_save(self):
        """
        Test that updating with an enum value and saving converts to str.
        """
        post = Post.objects.create(title=MyChoice.FIRST_CHOICE, body="test")

        # Update with different enum value
        post.title = MyChoice.SECOND_CHOICE
        post.save()

        # Should be converted to str
        self.assertIsInstance(post.title, str)
        self.assertEqual(str(post.title), "second")
        self.assertEqual(post.title, MyChoice.SECOND_CHOICE)


class IntegerChoicesFieldModel(models.Model):
    """Model for testing IntegerChoices with IntegerField."""
    number = models.IntegerField(choices=MyIntChoice.choices)

    class Meta:
        app_label = 'model_fields'


class IntegerChoicesFieldValueTest(TestCase):
    """Test that IntegerChoices values are properly converted to int."""

    def test_integerchoices_value_after_save(self):
        """
        Test that IntegerChoices enum values are converted to int after save.
        """
        # Create instance with enum value
        obj = IntegerChoicesFieldModel(number=MyIntChoice.ONE)

        # After save, it should be a plain int
        obj.save()

        # Verify the value is now a plain int, not an enum
        self.assertIsInstance(obj.number, int)
        # Verify it equals the underlying value
        self.assertEqual(obj.number, 1)
        # Verify the value compares equal to the enum
        self.assertEqual(obj.number, MyIntChoice.ONE)

    def test_integerchoices_value_after_retrieve(self):
        """
        Test that IntegerChoices values are int when retrieved from database.
        """
        obj = IntegerChoicesFieldModel.objects.create(number=MyIntChoice.TWO)

        # Retrieve from database
        retrieved = IntegerChoicesFieldModel.objects.get(pk=obj.pk)

        # Should be a plain int
        self.assertIsInstance(retrieved.number, int)
        self.assertEqual(retrieved.number, 2)
        self.assertEqual(retrieved.number, MyIntChoice.TWO)

    def test_integerchoices_consistency(self):
        """
        Test that saved and retrieved instances have consistent value types.
        """
        # Create and save
        obj1 = IntegerChoicesFieldModel(number=MyIntChoice.ONE)
        obj1.save()

        # Retrieve from database
        obj2 = IntegerChoicesFieldModel.objects.get(pk=obj1.pk)

        # Both should have the same type
        self.assertEqual(type(obj1.number), type(obj2.number))
        # Both should be plain int
        self.assertEqual(type(obj1.number), int)
        # Both should equal the enum
        self.assertEqual(obj1.number, MyIntChoice.ONE)
        self.assertEqual(obj2.number, MyIntChoice.ONE)
