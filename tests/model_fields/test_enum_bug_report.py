"""
Test case from the original bug report.
This reproduces the exact scenario described in the issue.
"""
from django.db import models
from django.test import TestCase
from django.utils.translation import gettext_lazy as _

from .models import Post


class MyChoice(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice, it is")
    SECOND_CHOICE = "second", _("The second choice, it is")


class EnumTest(TestCase):
    def setUp(self) -> None:
        self.my_object = Post.objects.create(
            title=MyChoice.FIRST_CHOICE,
            body="test"
        )

    def test_created_object_is_str(self):
        """Test from the original bug report - created object."""
        my_object = self.my_object
        self.assertIsInstance(my_object.title, str)
        self.assertEqual(str(my_object.title), "first")

    def test_retrieved_object_is_str(self):
        """Test from the original bug report - retrieved object."""
        my_object = Post.objects.last()
        self.assertIsInstance(my_object.title, str)
        self.assertEqual(str(my_object.title), "first")
