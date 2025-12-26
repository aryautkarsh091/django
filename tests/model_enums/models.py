from django.db import models


class MyChoice(models.TextChoices):
    FIRST_CHOICE = "first", "The first choice"
    SECOND_CHOICE = "second", "The second choice"


class IntChoice(models.IntegerChoices):
    ONE = 1, "First"
    TWO = 2, "Second"


class MyModel(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyChoice.choices)
    my_int_value = models.IntegerField(choices=IntChoice.choices)

    class Meta:
        app_label = 'model_enums'
