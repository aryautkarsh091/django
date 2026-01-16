import os
import django
import datetime

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

# Setup Django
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
        USE_TZ=True,
    )

django.setup()

from django.db import models, connection
from django.db.models import F

# Create a test model
class Experiment(models.Model):
    estimated_time = models.DurationField()
    
    class Meta:
        app_label = 'test'

# Create the table
with connection.schema_editor() as schema_editor:
    schema_editor.create_model(Experiment)

# Create test data
exp = Experiment.objects.create(estimated_time=datetime.timedelta(hours=2))

# Try the problematic query
print("Testing duration-only expression...")
delta = datetime.timedelta(days=1)
try:
    result = list(Experiment.objects.annotate(duration=F('estimated_time') + delta))
    print(f"Success! Result: {result[0].duration}")
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
