"""
Models for testing TextChoices/IntegerChoices with model fields
"""
from django.db import models
from django.utils.translation import gettext_lazy as _


class TextChoiceModel(models.Model):
    """Model for testing TextChoices with CharField."""

    class MyTextChoices(models.TextChoices):
        FIRST_CHOICE = "first", _("The first choice, it is")
        SECOND_CHOICE = "second", _("The second choice, it is")

    my_str_value = models.CharField(max_length=10, choices=MyTextChoices.choices)


class IntegerChoiceModel(models.Model):
    """Model for testing IntegerChoices with IntegerField."""

    class MyIntegerChoices(models.IntegerChoices):
        FIRST = 1, _("First")
        SECOND = 2, _("Second")

    my_int_value = models.IntegerField(choices=MyIntegerChoices.choices)
