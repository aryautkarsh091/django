"""Test case to reproduce the issue with ordering on related field __pk"""
import os
import sys

# Add the Django directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

os.environ['DJANGO_SETTINGS_MODULE'] = 'tests.test_sqlite'

# Simplified direct test without using django.setup()
from django.db import models
from django.core import checks

# Define test models directly
class Option(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'test_app'

class SomeModel(models.Model):
    option = models.ForeignKey(Option, on_delete=models.CASCADE)

    class Meta:
        app_label = 'test_app'
        ordering = ['option__pk']

print("Testing ordering with 'option__pk'...")
errors = SomeModel.check()

if errors:
    print("\nISSUE REPRODUCED:")
    for error in errors:
        print(f"  {error.id}: {error.msg}")
    print()
else:
    print("\nNo errors found - issue may be fixed!\n")

sys.exit(1 if errors else 0)
