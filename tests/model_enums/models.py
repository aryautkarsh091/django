from django.db import models
from django.utils.translation import gettext_lazy as _


class MyTextChoices(models.TextChoices):
    FIRST = "first", _("The first choice")
    SECOND = "second", _("The second choice")


class MyIntegerChoices(models.IntegerChoices):
    FIRST = 1, _("The first choice")
    SECOND = 2, _("The second choice")


class MyModel(models.Model):
    text_field = models.CharField(max_length=10, choices=MyTextChoices.choices)
    int_field = models.IntegerField(choices=MyIntegerChoices.choices)

    class Meta:
        app_label = 'model_enums'
