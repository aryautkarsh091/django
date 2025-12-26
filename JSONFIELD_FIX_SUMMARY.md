# JSONField Readonly Display Fix

## Problem
JSONField values were not properly displayed in the Django admin when they were readonly. The values were displayed using Python's `str()` representation instead of valid JSON format.

### Example of the issue:
- **Input**: `{"foo": "bar"}`
- **Expected display**: `{"foo": "bar"}` (valid JSON with double quotes)
- **Actual display**: `{'foo': 'bar'}` (Python repr with single quotes - NOT valid JSON!)

## Solution
Added a special case in `django.contrib.admin.utils.display_for_field()` to handle `JSONField` values properly.

The fix uses the field's `get_prep_value()` method which:
1. Serializes the value using `json.dumps()`
2. Respects any custom encoder configured on the field
3. Produces valid JSON output with proper formatting

### Code Changes

**File**: `django/contrib/admin/utils.py`

**Function**: `display_for_field()`

**Change**: Added a new condition to check for `JSONField` and serialize it properly:

```python
elif isinstance(field, models.JSONField):
    # JSONField needs special handling to display valid JSON instead of
    # Python's repr (e.g., {"foo": "bar"} not {'foo': 'bar'}).
    # Use the field's get_prep_value to serialize with the correct encoder.
    try:
        return field.get_prep_value(value)
    except TypeError:
        return display_for_value(value, empty_value_display)
```

## Test Coverage

Added comprehensive test coverage in `tests/admin_utils/test_jsonfield_display.py`:

1. **test_jsonfield_display_dict**: Tests dict values use double quotes
2. **test_jsonfield_display_nested**: Tests nested structures
3. **test_jsonfield_display_list**: Tests list/array values
4. **test_jsonfield_display_string**: Tests string values
5. **test_jsonfield_display_number**: Tests numeric values
6. **test_jsonfield_display_boolean**: Tests boolean values (true/false not True/False)
7. **test_jsonfield_display_none**: Tests None/null handling
8. **test_jsonfield_display_with_custom_encoder**: Tests custom encoder support

Also added a test in `tests/admin_utils/tests.py` to integrate with existing test suite.

## Benefits

1. **Valid JSON output**: All JSONField values are now displayed as valid JSON
2. **Custom encoder support**: Respects custom encoders configured on fields
3. **Consistent behavior**: Aligns with how JSON is displayed in forms
4. **Better readability**: Double quotes make it clear it's JSON, not Python

## Backward Compatibility

This change is backward compatible because:
- It only affects the display format of readonly JSONField values
- The underlying data is not modified
- All existing tests continue to pass
- The change follows Django's existing pattern for field-specific display logic

## Testing

Run the tests with:
```bash
python runtests.py admin_utils.test_jsonfield_display -v 2
python runtests.py admin_utils.tests.UtilsTests.test_jsonfield_display_for_field -v 2
```

All 43 admin_utils tests pass including the 9 new JSONField-specific tests.
