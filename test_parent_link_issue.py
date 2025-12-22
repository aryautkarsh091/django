"""
Test to reproduce the parent_link issue where multiple OneToOneField references
to the parent model cause confusion in parent link detection.
"""
import django
from django.conf import settings

# Configure Django settings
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

from django.db import models

print("Test 1: document_ptr declared BEFORE origin (should fail in current code)")
try:
    class Document1(models.Model):
        class Meta:
            app_label = 'test'

    class Picking1(Document1):
        document_ptr = models.OneToOneField(Document1, on_delete=models.CASCADE, parent_link=True, related_name='+')
        origin = models.OneToOneField(Document1, related_name='picking', on_delete=models.PROTECT)

        class Meta:
            app_label = 'test'

    print("  ✓ SUCCESS: Model created without error")
except Exception as e:
    print(f"  ✗ FAILED: {e}")

print("\nTest 2: origin declared BEFORE document_ptr (works in current code)")
try:
    class Document2(models.Model):
        class Meta:
            app_label = 'test'

    class Picking2(Document2):
        origin = models.OneToOneField(Document2, related_name='picking', on_delete=models.PROTECT)
        document_ptr = models.OneToOneField(Document2, on_delete=models.CASCADE, parent_link=True, related_name='+')

        class Meta:
            app_label = 'test'

    print("  ✓ SUCCESS: Model created without error")
except Exception as e:
    print(f"  ✗ FAILED: {e}")

print("\nTest 3: Only parent_link field, no additional OneToOne (should always work)")
try:
    class Document3(models.Model):
        class Meta:
            app_label = 'test'

    class Picking3(Document3):
        document_ptr = models.OneToOneField(Document3, on_delete=models.CASCADE, parent_link=True, related_name='+')

        class Meta:
            app_label = 'test'

    print("  ✓ SUCCESS: Model created without error")
except Exception as e:
    print(f"  ✗ FAILED: {e}")
