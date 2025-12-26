"""
Test script to reproduce the issue with __pk in Meta.ordering
"""
from django.db import models
from django.conf import settings

# Configure minimal Django settings
if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
        ],
        SECRET_KEY='test-secret-key',
    )

import django
django.setup()

# Create test models
class Parent(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        app_label = 'test_app'

class Child(models.Model):
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE)

    class Meta:
        app_label = 'test_app'
        ordering = ['parent__pk']

# Run checks
print("Testing Child model with ordering=['parent__pk']")
errors = Child.check()
if errors:
    print("Errors found:")
    for error in errors:
        print(f"  - {error.id}: {error.msg}")
else:
    print("No errors found - pk ordering is working correctly!")

# Also test with id field
class Child2(models.Model):
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE)

    class Meta:
        app_label = 'test_app'
        ordering = ['parent__id']

print("\nTesting Child2 model with ordering=['parent__id']")
errors = Child2.check()
if errors:
    print("Errors found:")
    for error in errors:
        print(f"  - {error.id}: {error.msg}")
else:
    print("No errors found - id ordering is working correctly!")
