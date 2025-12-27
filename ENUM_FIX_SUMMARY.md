# Fix for TextChoices/IntegerChoices Field Value Type Issue

## Problem Description

When creating a model instance with a TextChoices or IntegerChoices enum value, the field value had a differing type compared to when the instance was retrieved from the database. This caused inconsistent behavior, particularly with string representation.

### Original Issue

```python
from django.db import models
from django.utils.translation import gettext_lazy as _

class MyChoice(models.TextChoices):
    FIRST_CHOICE = "first", _("The first choice, it is")
    SECOND_CHOICE = "second", _("The second choice, it is")

class MyObject(models.Model):
    my_str_value = models.CharField(max_length=10, choices=MyChoice.choices)

# Create object with enum value
my_object = MyObject.objects.create(my_str_value=MyChoice.FIRST_CHOICE)
str(my_object.my_str_value)  # Returns "MyChoice.FIRST_CHOICE" ❌

# Retrieve object from database
retrieved_object = MyObject.objects.last()
str(retrieved_object.my_str_value)  # Returns "first" ✓
```

The problem was that `str(my_object.my_str_value)` would return `"MyChoice.FIRST_CHOICE"` instead of `"first"`, causing issues when communicating with external APIs or any context where the actual value is expected.

## Root Cause

The issue occurred because:

1. TextChoices/IntegerChoices are enums that inherit from both their base type (str/int) and `enum.Enum`
2. When an enum value was assigned to a field, it was stored as the enum object itself
3. CharField and IntegerField's `to_python()` methods checked `isinstance(value, str)` or similar before checking for enum instances
4. Since TextChoices inherits from `str`, it matched the isinstance check and returned early without extracting the underlying value

## Solution

The fix involves updating the field conversion methods to properly handle enum values by extracting their `.value` attribute before other type checks:

### Changes Made

1. **Field.get_prep_value()** - Base field class:
   - Added check for `enum.Enum` instances
   - Extracts `.value` attribute when preparing values for database storage

2. **CharField.to_python()** - Fixed order of type checks:
   - Check for `enum.Enum` BEFORE checking for `str`
   - This ensures TextChoices enums are converted to their underlying string value

3. **IntegerField.to_python()** - Added enum handling:
   - Extract `.value` from enum instances before converting to int
   - Ensures IntegerChoices work correctly

4. **TextField.to_python()** - Same fix as CharField:
   - Check for `enum.Enum` before checking for `str`

## Files Modified

- `django/db/models/fields/__init__.py`:
  - `Field.get_prep_value()` (lines ~791-801)
  - `CharField.to_python()` (lines ~1016-1026)
  - `IntegerField.to_python()` (lines ~1779-1793)
  - `TextField.to_python()` (lines ~2042-2052)

## Tests Added

Two new test files were added to verify the fix:

1. `tests/model_enums/test_field_values.py` - Unit tests for field conversion methods
2. `tests/model_enums/test_enum_field_integration.py` - Integration tests simulating the bug scenario

All tests pass, and existing test suites continue to pass:
- model_enums: 21 tests pass (2 pre-existing Python 3.11 compatibility errors)
- model_fields: 310 tests pass
- basic: 57 tests pass

## Behavior After Fix

```python
# Create object with enum value
my_object = MyObject.objects.create(my_str_value=MyChoice.FIRST_CHOICE)
str(my_object.my_str_value)  # Now returns "first" ✓
isinstance(my_object.my_str_value, str)  # True ✓

# Retrieve object from database
retrieved_object = MyObject.objects.last()
str(retrieved_object.my_str_value)  # Returns "first" ✓

# Both have consistent behavior! 🎉
str(my_object.my_str_value) == str(retrieved_object.my_str_value)  # True ✓
```

## Backwards Compatibility

The changes are backwards compatible:
- Plain string/int values continue to work as before
- Enum values are now properly converted to their underlying values
- Database queries with enum values work correctly
- No API changes or deprecations needed

## Benefits

1. **Consistent behavior** - Created and retrieved objects now have the same type and string representation
2. **API communication** - No more sending "MyEnum.VALUE" to external APIs when "value" was expected
3. **Type safety** - Values are properly typed (str/int) rather than enum instances
4. **Standards compliance** - Fields now properly convert their input values as documented
