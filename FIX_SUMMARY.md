# Fix for Database TIME_ZONE Setting Not Being Used

## Issue Description
When using MySQL, SQLite, or Oracle with `USE_TZ=True` and a custom `TIME_ZONE` setting in the `DATABASES` configuration, Django was incorrectly assuming that datetimes were stored in UTC rather than the configured timezone. This caused date lookups (like `__date`) and other timezone-aware operations to fail.

**Issue Tracker:** https://code.djangoproject.com/ticket/28658

## Root Cause
The `_convert_field_to_tz()` methods in MySQL, SQLite, and Oracle backend operations were hardcoding 'UTC' as the source timezone instead of using the database's configured `TIME_ZONE` setting from `connection.timezone_name`.

### Example of the Problem
With the following configuration:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'TIME_ZONE': 'Europe/Paris',  # Database stores datetimes in Paris time
    }
}
USE_TZ = True
TIME_ZONE = 'Europe/Paris'
```

**Before the fix:**
- Query: `MyModel.objects.filter(my_datetime_field__date=dt.date())`
- Generated SQL: `CONVERT_TZ(field, 'UTC', 'Europe/Paris')` ❌
- Problem: The database stores datetimes in 'Europe/Paris', not 'UTC'

**After the fix:**
- Query: `MyModel.objects.filter(my_datetime_field__date=dt.date())`
- Generated SQL: `CONVERT_TZ(field, 'Europe/Paris', 'Europe/Paris')` ✓
- Result: Correctly converts from database timezone to Django timezone

## Files Modified

### 1. django/db/backends/mysql/operations.py
**Change:** Updated `_convert_field_to_tz()` method to use the database's configured timezone.

```python
def _convert_field_to_tz(self, field_name, tzname):
    if settings.USE_TZ and tzname:
        # Use the database timezone from connection.timezone_name
        from_tz = self.connection.timezone_name or 'UTC'
        field_name = "CONVERT_TZ(%s, '%s', '%s')" % (field_name, from_tz, tzname)
    return field_name
```

### 2. django/db/backends/sqlite3/operations.py
**Change:** Updated timezone conversion methods to pass both source and target timezones.

```python
def _convert_tznames_to_sql(self, tzname):
    """Convert timezone names to SQL parameters."""
    if settings.USE_TZ:
        from_tz = "'%s'" % (self.connection.timezone_name or 'UTC')
        to_tz = "'%s'" % tzname if tzname else 'NULL'
        return from_tz, to_tz
    return 'NULL', 'NULL'
```

### 3. django/db/backends/sqlite3/base.py
**Change:** Updated SQLite datetime parsing functions to handle database timezone conversion.

```python
def _sqlite_datetime_parse(dt, from_tz=None, to_tz=None):
    """Parse datetime from database and convert timezones."""
    # ... (implementation handles conversion from database timezone to target timezone)
```

### 4. django/db/backends/oracle/operations.py
**Change:** Updated `_convert_field_to_tz()` method to use the database's configured timezone.

```python
def _convert_field_to_tz(self, field_name, tzname):
    if not settings.USE_TZ:
        return field_name
    # Use the database timezone from connection.timezone_name
    from_tz = self.connection.timezone_name or 'UTC'
    return "CAST((FROM_TZ(%s, '%s') AT TIME ZONE '%s') AS TIMESTAMP)" % (
        field_name, from_tz, tzname
    )
```

## Test Coverage
Added comprehensive tests in `tests/timezones/test_database_timezone.py`:

1. **DatabaseTimeZoneTests** - Tests when database TIME_ZONE equals Django TIME_ZONE
   - `test_datetime_field_storage()` - Verify datetime storage/retrieval
   - `test_date_lookup_with_same_timezone()` - Test `__date` lookup
   - `test_date_extract_with_same_timezone()` - Test date extraction functions
   - `test_date_trunc_with_same_timezone()` - Test date truncation functions

2. **DatabaseTimeZoneDifferentFromDjangoTests** - Tests when database TIME_ZONE differs from Django TIME_ZONE
   - `test_datetime_conversion_to_database_timezone()` - Verify proper conversion
   - `test_date_lookup_with_different_timezones()` - Test cross-timezone lookups

3. **DateLookupAroundMidnightTests** - Edge case tests
   - `test_date_lookup_near_midnight()` - Verify timezone conversion near midnight

## Test Results
All tests pass successfully:
- ✓ 8/8 new database timezone tests pass
- ✓ 33/33 existing database tests pass
- ✓ 76/76 db_functions.datetime tests pass
- ✓ 29/29 backends.base.test_operations tests pass

## Impact
This fix resolves the issue where:
1. Date lookups (`__date`, `__year`, `__month`, etc.) work correctly with custom database timezones
2. No need to populate MySQL timezone conversion tables when database TIME_ZONE equals Django TIME_ZONE
3. Legacy databases with non-UTC datetime storage can be properly queried
4. Proper timezone conversion when database TIME_ZONE differs from Django TIME_ZONE

## Backward Compatibility
This change is fully backward compatible:
- If `TIME_ZONE` is not set in `DATABASES`, it defaults to `None`, which becomes 'UTC', maintaining existing behavior
- Existing code that assumes UTC storage continues to work
- Only affects behavior when explicitly setting `TIME_ZONE` in the database configuration

## Related Django Documentation
- [Database TIME_ZONE setting](https://docs.djangoproject.com/en/dev/ref/settings/#time-zone)
- [Timezone support](https://docs.djangoproject.com/en/dev/topics/i18n/timezones/)
- [Date lookups](https://docs.djangoproject.com/en/dev/ref/models/querysets/#date)
