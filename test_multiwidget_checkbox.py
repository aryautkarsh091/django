"""
Test to check if MultiWidget has the same checkbox bug.
"""
import django
from django.conf import settings

# Configure Django settings
settings.configure(
    DEBUG=True,
    SECRET_KEY='test-secret-key',
    INSTALLED_APPS=[
        'django.contrib.postgres',
    ],
)
django.setup()

from django import forms


class BoolArrayWidget(forms.MultiWidget):
    """Custom MultiWidget with checkboxes."""

    def __init__(self, **kwargs):
        widgets = [forms.CheckboxInput() for _ in range(5)]
        super().__init__(widgets, **kwargs)

    def decompress(self, value):
        if value:
            return value
        return [None] * 5


# Test WITHOUT id (this is where MultiWidget might fail)
print("Testing MultiWidget without id attribute:")
widget = BoolArrayWidget()
context = widget.get_context('test_field', [True, False, True, False, False], {})

subwidgets = context['widget']['subwidgets']
expected = [True, False, True, False, False]
actual = [subwidget['attrs'].get('checked', False) for subwidget in subwidgets]

print(f"  Expected: {expected}")
print(f"  Actual:   {actual}")

if actual == expected:
    print("  ✓ MultiWidget without id: PASSED")
else:
    print("  ✗ MultiWidget without id: FAILED - Same bug exists!")

# Test WITH id (this should work because MultiWidget creates a copy)
print("\nTesting MultiWidget with id attribute:")
widget = BoolArrayWidget()
context = widget.get_context('test_field', [True, False, True, False, False], {'id': 'test'})

subwidgets = context['widget']['subwidgets']
expected = [True, False, True, False, False]
actual = [subwidget['attrs'].get('checked', False) for subwidget in subwidgets]

print(f"  Expected: {expected}")
print(f"  Actual:   {actual}")

if actual == expected:
    print("  ✓ MultiWidget with id: PASSED")
else:
    print("  ✗ MultiWidget with id: FAILED")
