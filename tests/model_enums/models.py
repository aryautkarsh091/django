from django.db import models
from django.utils.translation import gettext_lazy as _


class MyTextChoice(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice, it is")
    SECOND_CHOICE = "second", _("The second choice, it is")


class MyIntChoice(models.IntegerChoices):
    FIRST = 1, _("First")
    SECOND = 2, _("Second")


class MyTextModel(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyTextChoice.choices)

    class Meta:
        app_label = 'model_enums'


class MyIntModel(models.Model):
    my_int_value = models.IntegerField(choices=MyIntChoice.choices)

    class Meta:
        app_label = 'model_enums'
