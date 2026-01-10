# Fix for Database TIME_ZONE Setting in Date Lookups

## Issue Description

When `USE_TZ` is `True` and a database-specific `TIME_ZONE` is configured in the `DATABASES` settings, the timezone-aware date/datetime lookups (like `__date`, `__year`, etc.) were incorrectly assuming that datetime values in the database were stored in UTC, rather than using the configured database `TIME_ZONE`.

This caused queries like `MyModel.objects.filter(my_datetime_field__date=some_date)` to fail or return incorrect results when the database's `TIME_ZONE` setting was different from UTC.

### Example of the Problem

```python
# settings.py
USE_TZ = True
TIME_ZONE = 'Europe/Paris'
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'TIME_ZONE': 'Europe/Paris',  # Database stores datetimes in Paris timezone
        # ... other settings
    }
}

# In code:
dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50))  # Paris time
MyModel.objects.filter(my_datetime_field=dt).exists()  # Works correctly
MyModel.objects.filter(my_datetime_field__date=dt.date()).exists()  # FAILS - was using UTC instead of Paris
```

The generated SQL was converting from 'UTC' to 'Europe/Paris', but should have been converting from 'Europe/Paris' to 'Europe/Paris' (no conversion needed in this case).

## Root Cause

The database backend operations classes (MySQL, SQLite, Oracle) were hardcoding 'UTC' as the source timezone when performing timezone conversions in SQL queries, instead of using the connection's configured `TIME_ZONE` setting from `self.connection.timezone_name`.

## Files Modified

### 1. `django/db/backends/mysql/operations.py`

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
        field_name = "CONVERT_TZ(%s, '%s', '%s')" % (field_name, self.connection.timezone_name, tzname)
    return field_name
```

**Explanation:** Changed from hardcoded 'UTC' to use `self.connection.timezone_name`, which respects the database's `TIME_ZONE` setting.

### 2. `django/db/backends/sqlite3/base.py`

**Changed:** Multiple helper functions and their signatures

**Key Changes:**

a) `_sqlite_datetime_parse()` - Now accepts source timezone parameter:
```python
def _sqlite_datetime_parse(dt, tzname=None, from_tzname=None):
    if dt is None:
        return None
    try:
        dt = backend_utils.typecast_timestamp(dt)
    except (TypeError, ValueError):
        return None
    if tzname is not None:
        if from_tzname is None:
            from_tzname = 'UTC'
        # Make the naive datetime aware in the source timezone first
        dt = timezone.make_aware(dt, pytz.timezone(from_tzname))
        # Then convert to the target timezone
        dt = timezone.localtime(dt, pytz.timezone(tzname))
    return dt
```

b) Updated function signatures:
- `_sqlite_datetime_cast_date(dt, tzname, from_tzname=None)`
- `_sqlite_datetime_cast_time(dt, tzname, from_tzname=None)`
- `_sqlite_datetime_extract(lookup_type, dt, tzname=None, from_tzname=None)`
- `_sqlite_datetime_trunc(lookup_type, dt, tzname, from_tzname=None)`

c) Registered new function versions with 3 and 4 parameters in `get_new_connection()`:
```python
conn.create_function("django_datetime_cast_date", 2, _sqlite_datetime_cast_date)
conn.create_function("django_datetime_cast_date", 3, _sqlite_datetime_cast_date)  # NEW
conn.create_function("django_datetime_cast_time", 2, _sqlite_datetime_cast_time)
conn.create_function("django_datetime_cast_time", 3, _sqlite_datetime_cast_time)  # NEW
conn.create_function("django_datetime_extract", 3, _sqlite_datetime_extract)
conn.create_function("django_datetime_extract", 4, _sqlite_datetime_extract)  # NEW
conn.create_function("django_datetime_trunc", 3, _sqlite_datetime_trunc)
conn.create_function("django_datetime_trunc", 4, _sqlite_datetime_trunc)  # NEW
```

**Explanation:** SQLite uses Python UDFs (User Defined Functions) for datetime operations. These needed to be updated to accept and use the source timezone parameter. The functions now properly interpret naive datetime strings as being in the database's timezone before converting to the target timezone.

### 3. `django/db/backends/sqlite3/operations.py`

**Changed:** Updated SQL generation methods to pass database timezone

**Methods Modified:**
- `datetime_cast_date_sql()`
- `datetime_cast_time_sql()`
- `datetime_extract_sql()`
- `datetime_trunc_sql()`

**Example Before:**
```python
def datetime_cast_date_sql(self, field_name, tzname):
    return "django_datetime_cast_date(%s, %s)" % (
        field_name, self._convert_tzname_to_sql(tzname),
    )
```

**Example After:**
```python
def datetime_cast_date_sql(self, field_name, tzname):
    return "django_datetime_cast_date(%s, %s, %s)" % (
        field_name, self._convert_tzname_to_sql(tzname),
        self._convert_tzname_to_sql(self.connection.timezone_name),
    )
```

**Explanation:** Now passes both the target timezone (`tzname`) and the source timezone (`self.connection.timezone_name`) to the SQLite UDFs.

### 4. `django/db/backends/oracle/operations.py`

**Changed:** `_convert_field_to_tz()` method

**Before:**
```python
def _convert_field_to_tz(self, field_name, tzname):
    if not settings.USE_TZ:
        return field_name
    if not self._tzname_re.match(tzname):
        raise ValueError("Invalid time zone name: %s" % tzname)
    # Convert from UTC to local time, returning TIMESTAMP WITH TIME ZONE
    # and cast it back to TIMESTAMP to strip the TIME ZONE details.
    return "CAST((FROM_TZ(%s, '0:00') AT TIME ZONE '%s') AS TIMESTAMP)" % (field_name, tzname)
```

**After:**
```python
def _convert_field_to_tz(self, field_name, tzname):
    if not settings.USE_TZ:
        return field_name
    if not self._tzname_re.match(tzname):
        raise ValueError("Invalid time zone name: %s" % tzname)
    # Get the database connection's timezone
    db_tzname = self.connection.timezone_name
    if not self._tzname_re.match(db_tzname):
        raise ValueError("Invalid time zone name: %s" % db_tzname)
    # Convert from database timezone to target timezone, returning TIMESTAMP WITH TIME ZONE
    # and cast it back to TIMESTAMP to strip the TIME ZONE details.
    return "CAST((FROM_TZ(%s, '%s') AT TIME ZONE '%s') AS TIMESTAMP)" % (field_name, db_tzname, tzname)
```

**Explanation:** Changed from hardcoded '0:00' (UTC offset) to use `self.connection.timezone_name`. Oracle's `FROM_TZ` function needs a timezone offset or name to interpret the naive timestamp.

## Test Coverage

Created comprehensive test suite in `tests/datetimes/test_db_timezone.py` with the following test cases:

1. **test_date_lookup_with_database_timezone** - Tests basic __date lookup when database TIME_ZONE matches query timezone
2. **test_date_lookup_with_different_timezones** - Tests __date lookup when database and query timezones differ
3. **test_date_lookup_near_midnight** - Tests edge case near midnight to ensure dates don't shift incorrectly

## Backward Compatibility

These changes maintain full backward compatibility:

1. **Default behavior unchanged**: When no database-specific `TIME_ZONE` is set, `connection.timezone_name` returns 'UTC' by default, preserving existing behavior.

2. **SQLite function signatures**: SQLite UDFs are registered with multiple argument counts (2/3 and 3/4 parameters), allowing existing 2-parameter calls to continue working while new 3-parameter calls use the database timezone.

3. **No breaking changes**: All existing code continues to work. The fix only affects the internal SQL generation when a database-specific `TIME_ZONE` is configured.

## Testing Recommendations

To verify the fix works correctly:

1. Configure a database with a non-UTC `TIME_ZONE`:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',  # or sqlite3, oracle
        'TIME_ZONE': 'Europe/Paris',
        # ... other settings
    }
}
```

2. Test date lookups with timezone-aware datetimes:
```python
from django.utils import timezone
import datetime

dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50))
MyModel.objects.create(my_datetime_field=dt)

# Both should now work correctly
assert MyModel.objects.filter(my_datetime_field=dt).exists()
assert MyModel.objects.filter(my_datetime_field__date=dt.date()).exists()
```

3. Run the new test suite: `python manage.py test datetimes.test_db_timezone`

## Impact

This fix resolves issue #28333 and ensures that:
- Date/datetime lookups work correctly when database `TIME_ZONE` is configured
- Legacy databases with non-UTC timezones can be properly queried
- Timezone conversions in SQL queries use the correct source timezone
- The behavior matches Django's documented timezone handling

## Related Documentation

- Django Timezone Documentation: https://docs.djangoproject.com/en/stable/topics/i18n/timezones/
- DATABASES TIME_ZONE Setting: https://docs.djangoproject.com/en/stable/ref/settings/#time-zone
- Date Lookups: https://docs.djangoproject.com/en/stable/ref/models/querysets/#date
