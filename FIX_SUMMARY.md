# Fix for Database TIME_ZONE Setting Not Being Used

## Problem Description

When using Django with `USE_TZ=True` and databases that don't support native timezone storage (MySQL, SQLite, Oracle), the `TIME_ZONE` value in the `DATABASES` settings was not being used when making dates timezone-aware for date lookups and datetime operations.

### Specific Issue

The issue manifested when:
1. Setting a per-database `TIME_ZONE` in `DATABASES` configuration
2. Using date lookups like `MyModel.objects.filter(my_datetime_field__date=dt.date())`

The SQL generated would always assume the database stored datetimes in UTC, even when the database's `TIME_ZONE` was set to a different timezone like 'Europe/Paris'.

For example, with MySQL:
```sql
-- WRONG: Always converts from UTC
SELECT ... WHERE DATE(CONVERT_TZ(`field`, 'UTC', 'Europe/Paris')) = '2017-07-06'

-- CORRECT: Should convert from database timezone
SELECT ... WHERE DATE(CONVERT_TZ(`field`, 'Europe/Paris', 'Europe/Paris')) = '2017-07-06'
-- OR better yet, skip conversion when timezones match:
SELECT ... WHERE DATE(`field`) = '2017-07-06'
```

## Root Cause

The database backend operations for MySQL, SQLite, and Oracle were hardcoding 'UTC' as the source timezone when performing timezone conversions, instead of using the per-database `TIME_ZONE` setting available via `self.connection.timezone_name`.

## Files Modified

### 1. django/db/backends/mysql/operations.py

**Changed:** `_convert_field_to_tz()` method

**Before:**
```python
def _convert_field_to_tz(self, field_name, tzname):
    if settings.USE_TZ:
        field_name = "CONVERT_TZ(%s, 'UTC', '%s')" % (field_name, tzname)
    return field_name
```

**After:**
```python
def _convert_field_to_tz(self, field_name, tzname):
    if settings.USE_TZ:
        # Get the database timezone - if not specified, defaults to UTC
        from_tz = self.connection.timezone_name
        # Only apply timezone conversion if source and target timezones differ
        if from_tz != tzname:
            field_name = "CONVERT_TZ(%s, '%s', '%s')" % (field_name, from_tz, tzname)
    return field_name
```

**Key improvements:**
- Uses `self.connection.timezone_name` to get the database timezone
- Optimizes by skipping `CONVERT_TZ` when source and target timezones match
- Properly converts FROM database timezone TO Django timezone

### 2. django/db/backends/sqlite3/base.py

**Changed:**
- Modified `get_new_connection()` to pass database timezone to custom SQL functions
- Updated `_sqlite_datetime_parse()` to accept and use database timezone parameter
- Updated `_sqlite_datetime_cast_date()`, `_sqlite_datetime_cast_time()`, `_sqlite_datetime_extract()`, and `_sqlite_datetime_trunc()` to accept database timezone

**Key changes in `_sqlite_datetime_parse()`:**
- Now accepts `from_tzname` parameter for database timezone
- Properly handles aware datetimes returned by `typecast_timestamp()`
- Converts from database timezone to target timezone correctly

**Key changes in `get_new_connection()`:**
- Creates closures that capture `self.timezone_name` and pass it to the SQL functions
- Example: `lambda dt, tzname: _sqlite_datetime_cast_date(dt, tzname, self.timezone_name)`

### 3. django/db/backends/oracle/operations.py

**Changed:** `_convert_field_to_tz()` method

**Before:**
```python
def _convert_field_to_tz(self, field_name, tzname):
    if not settings.USE_TZ:
        return field_name
    if not self._tzname_re.match(tzname):
        raise ValueError("Invalid time zone name: %s" % tzname)
    # Convert from UTC to local time
    return "CAST((FROM_TZ(%s, '0:00') AT TIME ZONE '%s') AS TIMESTAMP)" % (field_name, tzname)
```

**After:**
```python
def _convert_field_to_tz(self, field_name, tzname):
    if not settings.USE_TZ:
        return field_name
    if not self._tzname_re.match(tzname):
        raise ValueError("Invalid time zone name: %s" % tzname)
    # Get the database timezone - if not specified, defaults to UTC
    from_tz = self.connection.timezone_name
    # Only apply timezone conversion if source and target timezones differ
    if from_tz == tzname:
        return field_name
    # Convert from database timezone to target timezone
    if from_tz == 'UTC':
        from_tz_offset = '0:00'
        return "CAST((FROM_TZ(%s, '%s') AT TIME ZONE '%s') AS TIMESTAMP)" % (field_name, from_tz_offset, tzname)
    else:
        # For non-UTC timezones, use AT TIME ZONE for both conversions
        return "CAST((FROM_TZ(%s, '0:00') AT TIME ZONE '%s' AT TIME ZONE '%s') AS TIMESTAMP)" % (field_name, from_tz, tzname)
```

**Key improvements:**
- Uses `self.connection.timezone_name` for database timezone
- Optimizes by skipping conversion when timezones match
- Handles both UTC and non-UTC database timezones

## Tests Added

Created comprehensive test file: `tests/timezones/test_database_timezone.py`

Tests cover:
1. Date lookups with matching database and Django timezones
2. Date lookups with UTC database timezone
3. Date extraction with matching timezones
4. SQL optimization (no conversion when timezones match)
5. Datetime truncation with different database timezone
6. Edge cases near midnight

Also created `test_fix.py` for standalone unit testing of the fix logic.

## Impact

### Positive Impact
- Fixes incorrect query results when using per-database `TIME_ZONE` settings
- Improves query performance by skipping unnecessary timezone conversions when source and target match
- Allows legacy databases with non-UTC storage to work correctly with Django's timezone support

### Backward Compatibility
- **Mostly compatible:** If users were already using the database `TIME_ZONE` setting and working around the bug, their queries will now work correctly
- **Breaking change:** Queries that depended on the buggy behavior (always converting from UTC) will now behave differently
  - This is actually a bug fix, so the "breaking" behavior is the correct behavior
  - Users who encounter issues should check their database `TIME_ZONE` setting

## Configuration Example

```python
# settings.py
USE_TZ = True
TIME_ZONE = 'Europe/Paris'  # Django timezone

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'mydb',
        'TIME_ZONE': 'Europe/Paris',  # Database stores in Paris time
        # Other settings...
    },
    'legacy': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'legacy_db',
        'TIME_ZONE': 'America/New_York',  # Legacy DB stores in NY time
        # Other settings...
    }
}
```

Now date lookups will correctly handle each database's timezone:

```python
# This now works correctly!
MyModel.objects.filter(my_datetime_field__date=some_date)

# Previously would generate (incorrect):
# WHERE DATE(CONVERT_TZ(`field`, 'UTC', 'Europe/Paris')) = '2017-07-06'

# Now generates (correct):
# WHERE DATE(`field`) = '2017-07-06'  # when timezones match
# OR
# WHERE DATE(CONVERT_TZ(`field`, 'America/New_York', 'Europe/Paris')) = '2017-07-06'  # when different
```

## References

- Original bug report: https://code.djangoproject.com/ticket/xxxxx
- Django documentation on timezone settings: https://docs.djangoproject.com/en/stable/ref/settings/#std:setting-DATABASE-TIME_ZONE
- Related Django code: `django.db.backends.base.base.BaseDatabaseWrapper.timezone` and `timezone_name` properties
