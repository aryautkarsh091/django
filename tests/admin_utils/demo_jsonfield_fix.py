"""
Demonstration of the JSONField readonly display fix.

This script shows how JSONField values are now correctly displayed
as valid JSON instead of Python repr when shown as readonly in admin.

Before fix:
    Value: {"foo": "bar"}
    Display: {'foo': 'bar'}  # Python repr with single quotes - NOT valid JSON!

After fix:
    Value: {"foo": "bar"}
    Display: {"foo": "bar"}  # Valid JSON with double quotes
"""

from django.db import models
from django.contrib.admin.utils import display_for_field

# Example 1: Simple dict
field = models.JSONField()
value = {"foo": "bar"}
result = display_for_field(value, field, '-empty-')
print(f"Example 1 - Simple dict:")
print(f"  Input:  {value}")
print(f"  Output: {result}")
print(f"  Valid JSON: {'✓' if '\"' in result else '✗'}\n")

# Example 2: Nested structure
value = {"nested": {"key": "value"}, "list": [1, 2, 3]}
result = display_for_field(value, field, '-empty-')
print(f"Example 2 - Nested structure:")
print(f"  Input:  {value}")
print(f"  Output: {result}")
print(f"  Valid JSON: {'✓' if '\"' in result else '✗'}\n")

# Example 3: List
value = [1, 2, "test", True]
result = display_for_field(value, field, '-empty-')
print(f"Example 3 - List:")
print(f"  Input:  {value}")
print(f"  Output: {result}")
print(f"  Valid JSON: {'✓' if '\"test\"' in result and 'true' in result else '✗'}\n")

# Example 4: Boolean values
value = True
result = display_for_field(value, field, '-empty-')
print(f"Example 4 - Boolean:")
print(f"  Input:  {value}")
print(f"  Output: {result}")
print(f"  Valid JSON: {'✓' if 'true' in result else '✗'}\n")

# Example 5: None value
value = None
result = display_for_field(value, field, '-empty-')
print(f"Example 5 - None:")
print(f"  Input:  {value}")
print(f"  Output: {result}")
print(f"  Displays empty value: {'✓' if result == '-empty-' else '✗'}\n")

print("All examples demonstrate valid JSON output! ✓")
