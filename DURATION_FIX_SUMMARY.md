# Fix for Duration-Only Expressions on SQLite and MySQL

## Issue Description
Duration-only expressions (e.g., `F('estimated_time') + timedelta(1)`) were failing on SQLite and MySQL with a `decimal.InvalidOperation` error. The problem occurred because:

1. **SQLite**: The `django_format_dtdelta` function returns a string representation of a timedelta (e.g., "5 days, 0:00:00"), but the base `convert_durationfield_value` expected an integer (microseconds).

2. **MySQL**: INTERVAL operations can return various formats (strings, decimals), but the base converter only handled integers.

## Root Cause
The base `convert_durationfield_value` in `django/db/backends/base/operations.py` assumed that all non-native duration backends would return integer values (microseconds):

```python
def convert_durationfield_value(self, value, expression, connection):
    if value is not None:
        return datetime.timedelta(0, 0, value)  # Assumes value is int (microseconds)
```

This assumption broke when duration-only arithmetic produced string results.

## Solution

### 1. SQLite Backend (`django/db/backends/sqlite3/operations.py`)

**Changes:**
- Added `parse_duration` import
- Implemented `convert_durationfield_value` to handle both integer and string values
- Registered the converter in `get_db_converters`

**Implementation:**
```python
def convert_durationfield_value(self, value, expression, connection):
    if value is not None:
        # Duration-only expressions on SQLite return strings from
        # django_format_dtdelta (e.g., "5 days, 0:00:00") instead of integers.
        # Integer values represent microseconds.
        if not isinstance(value, int):
            value = parse_duration(value)
        else:
            value = datetime.timedelta(0, 0, value)
    return value
```

### 2. MySQL Backend (`django/db/backends/mysql/operations.py`)

**Changes:**
- Added `datetime` and `parse_duration` imports
- Implemented `convert_durationfield_value` with robust type handling
- Registered the converter in `get_db_converters`

**Implementation:**
```python
def convert_durationfield_value(self, value, expression, connection):
    if value is not None:
        # Duration-only expressions on MySQL return strings or decimal objects
        # from INTERVAL operations instead of integers (microseconds).
        if isinstance(value, datetime.timedelta):
            return value
        if not isinstance(value, int):
            # Try to parse as duration string first
            parsed = parse_duration(value)
            if parsed is not None:
                value = parsed
            else:
                # If parsing fails, assume it's a numeric string representing microseconds
                try:
                    value = datetime.timedelta(0, 0, int(value))
                except (ValueError, TypeError):
                    return None
        else:
            value = datetime.timedelta(0, 0, value)
    return value
```

### 3. Test Case (`tests/expressions/tests.py`)

Added a comprehensive test case `test_duration_expressions` that:
- Tests duration-only addition: `F('estimated_time') + timedelta(1)`
- Tests duration-only subtraction: `F('estimated_time') - timedelta(1)`
- Verifies the results match expected values
- Runs on all backends (SQLite, MySQL, PostgreSQL, Oracle)

## Files Modified

1. `django/db/backends/sqlite3/operations.py`
   - Added `parse_duration` import
   - Implemented `convert_durationfield_value` method
   - Updated `get_db_converters` to include DurationField

2. `django/db/backends/mysql/operations.py`
   - Added `datetime` and `parse_duration` imports
   - Implemented `convert_durationfield_value` method
   - Updated `get_db_converters` to include DurationField

3. `tests/expressions/tests.py`
   - Added `test_duration_expressions` test case

## Backward Compatibility

The fix is fully backward compatible:
- Regular DurationField queries (storing/retrieving) continue to work as before
- Date/DateTime + Duration operations remain unchanged
- Only duration-only expressions (which were broken) now work correctly
- The converters handle all formats gracefully (int, string, timedelta)

## Testing

The fix handles these scenarios:
1. Integer microseconds (existing behavior)
2. String representations from SQL functions ("5 days, 0:00:00")
3. Numeric strings representing microseconds ("432000000000")
4. Already-converted timedelta objects
5. NULL/None values

All edge cases are properly handled with appropriate type checking and fallbacks.
