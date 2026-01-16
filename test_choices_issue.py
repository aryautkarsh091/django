"""
Test to reproduce the TextChoices/IntegerChoices field value type issue.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
django.setup()

from django.db import models
from django.test import TestCase
from django.utils.translation import gettext_lazy as _

class MyChoice(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice, it is")
    SECOND_CHOICE = "second", _("The second choice, it is")

class MyIntChoice(models.IntegerChoices):
    ONE = 1, _("One")
    TWO = 2, _("Two")

class MyObject(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyChoice.choices)
    my_int_value = models.IntegerField(choices=MyIntChoice.choices, null=True)

    class Meta:
        app_label = 'test_app'

# Create tables
from django.db import connection
with connection.schema_editor() as schema_editor:
    schema_editor.create_model(MyObject)

# Test the issue
print("Testing TextChoices...")
my_object = MyObject(my_str_value=MyChoice.FIRST_CHOICE)
print(f"Before save - Type: {type(my_object.my_str_value)}, Value: {my_object.my_str_value}, Repr: {repr(my_object.my_str_value)}")
print(f"Before save - str(): {str(my_object.my_str_value)}")
print(f"Before save - Is instance of str: {isinstance(my_object.my_str_value, str)}")

my_object.save()
print(f"After save - Type: {type(my_object.my_str_value)}, Value: {my_object.my_str_value}, Repr: {repr(my_object.my_str_value)}")
print(f"After save - str(): {str(my_object.my_str_value)}")
print(f"After save - Is instance of str: {isinstance(my_object.my_str_value, str)}")

retrieved_object = MyObject.objects.get(pk=my_object.pk)
print(f"After retrieve - Type: {type(retrieved_object.my_str_value)}, Value: {retrieved_object.my_str_value}, Repr: {repr(retrieved_object.my_str_value)}")
print(f"After retrieve - str(): {str(retrieved_object.my_str_value)}")
print(f"After retrieve - Is instance of str: {isinstance(retrieved_object.my_str_value, str)}")

print("\nTesting IntegerChoices...")
my_object2 = MyObject(my_str_value=MyChoice.FIRST_CHOICE, my_int_value=MyIntChoice.ONE)
print(f"Before save - Type: {type(my_object2.my_int_value)}, Value: {my_object2.my_int_value}, Repr: {repr(my_object2.my_int_value)}")
print(f"Before save - Is instance of int: {isinstance(my_object2.my_int_value, int)}")

my_object2.save()
print(f"After save - Type: {type(my_object2.my_int_value)}, Value: {my_object2.my_int_value}, Repr: {repr(my_object2.my_int_value)}")
print(f"After save - Is instance of int: {isinstance(my_object2.my_int_value, int)}")

retrieved_object2 = MyObject.objects.get(pk=my_object2.pk)
print(f"After retrieve - Type: {type(retrieved_object2.my_int_value)}, Value: {retrieved_object2.my_int_value}, Repr: {repr(retrieved_object2.my_int_value)}")
print(f"After retrieve - Is instance of int: {isinstance(retrieved_object2.my_int_value, int)}")

# Drop tables
with connection.schema_editor() as schema_editor:
    schema_editor.delete_model(MyObject)
