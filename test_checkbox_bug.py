"""
Test to reproduce the checkbox bug with SplitArrayField and BooleanField.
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
from django.contrib.postgres.forms import SplitArrayField


class TestForm(forms.Form):
    bool_array = SplitArrayField(
        forms.BooleanField(required=False),
        size=5,
        required=False
    )


# Test with initial data that has True, False, True, False, False pattern
initial_data = {'bool_array': [True, False, True, False, False]}
form = TestForm(initial=initial_data)

# Render the widget context
widget_context = form.fields['bool_array'].widget.get_context(
    'bool_array',
    [True, False, True, False, False],
    {}
)

print("Subwidgets contexts:")
for i, subwidget in enumerate(widget_context['widget']['subwidgets']):
    checked = subwidget['attrs'].get('checked', False)
    print(f"  Subwidget {i}: checked={checked} (expected: {[True, False, True, False, False][i]})")

# Check for the bug
expected = [True, False, True, False, False]
actual = [subwidget['attrs'].get('checked', False) for subwidget in widget_context['widget']['subwidgets']]

if actual == expected:
    print("\n✓ Test PASSED: All checkboxes have correct state")
else:
    print(f"\n✗ Test FAILED:")
    print(f"  Expected: {expected}")
    print(f"  Actual:   {actual}")
    print("  BUG: Once a checkbox is checked, all subsequent checkboxes are also checked!")
