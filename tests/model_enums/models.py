from django.db import models


class TextChoiceModel(models.Model):
    class TextEnum(models.TextChoices):
        FIRST = "first", "First Choice"
        SECOND = "second", "Second Choice"

    text_field = models.CharField(max_length=10, choices=TextEnum.choices)

    class Meta:
        app_label = 'model_enums'


class IntegerChoiceModel(models.Model):
    class IntEnum(models.IntegerChoices):
        ONE = 1, "First Choice"
        TWO = 2, "Second Choice"

    int_field = models.IntegerField(choices=IntEnum.choices)

    class Meta:
        app_label = 'model_enums'
