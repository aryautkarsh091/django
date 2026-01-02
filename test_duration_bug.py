"""Test script to reproduce duration-only expression bug on SQLite/MySQL"""
import datetime
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

# Configure Django with SQLite
from django.conf import settings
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

django.setup()

from django.db import models, connection
from django.db.models import F

# Define test model
class Experiment(models.Model):
    name = models.CharField(max_length=100)
    estimated_time = models.DurationField()

    class Meta:
        app_label = 'test_app'

# Create the table
with connection.schema_editor() as schema_editor:
    schema_editor.create_model(Experiment)

# Create a test record
exp = Experiment.objects.create(
    name='Test Experiment',
    estimated_time=datetime.timedelta(days=1)
)

print("Created experiment with estimated_time:", exp.estimated_time)

# Try the problematic query
delta = datetime.timedelta(days=1)
print(f"\nTrying to annotate with F('estimated_time') + {delta}...")

try:
    result = list(Experiment.objects.annotate(duration=F('estimated_time') + delta))
    print("SUCCESS! Result:", result[0].duration)
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
