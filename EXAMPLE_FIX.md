# Real-World Example: How the Fix Resolves the Issue

## The Problem Scenario (From Bug Report)

You have a legacy MySQL database that stores datetimes in `Europe/Paris` timezone, not UTC.

### Settings Configuration

```python
# settings.py
USE_TZ = True
TIME_ZONE = 'Europe/Paris'  # Django app timezone

DATABASES = {
    'legacy': {
        'ENGINE': 'django.db.backends.mysql',
        'OPTIONS': {
            'read_default_file': '....cnf',
        },
        'TIME_ZONE': 'Europe/Paris',  # Database stores in Paris time
    },
}
```

### Model

```python
# models.py
from django.db import models

class MyModel(models.Model):
    my_datetime_field = models.DateTimeField()
```

### Test Data

In your database, you have a row with:
```sql
-- Database stores: 2017-07-06 20:50:00 (in Europe/Paris timezone, CEST UTC+2)
-- This represents: 2017-07-06 18:50:00 UTC
```

## The Bug: Before the Fix

### Python Code

```python
from django.utils import timezone
import datetime

# Create an aware datetime in Paris timezone
dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50))
# dt = datetime.datetime(2017, 7, 6, 20, 50, tzinfo=<DstTzInfo 'Europe/Paris' CEST+2:00:00 DST>)

# Try to query without date lookup - works!
MyModel.objects.filter(my_datetime_field=dt).exists()
# Returns: True

# Try to query with date lookup - FAILS!
MyModel.objects.filter(my_datetime_field__date=dt.date()).exists()
# Returns: False (WRONG!)
```

### Generated SQL (Bug)

```sql
-- Query without date lookup (CORRECT):
SELECT (1) AS `a` FROM `my_model`
WHERE `my_model`.`my_datetime_field` = '2017-07-06 20:50:00'
LIMIT 1;
-- Returns: 1 (found)

-- Query with date lookup (WRONG):
SELECT (1) AS `a` FROM `my_model`
WHERE DATE(CONVERT_TZ(`my_model`.`my_datetime_field`, 'UTC', 'Europe/Paris')) = '2017-07-06'
LIMIT 1;
-- Returns: 0 (not found)
```

### Why It Failed

The bug was in the `CONVERT_TZ` function call:
- It used `'UTC'` as the source timezone (hardcoded)
- But the database actually stores in `'Europe/Paris'`
- So `CONVERT_TZ` was converting `2017-07-06 20:50:00` assuming it was UTC
- Which would be `2017-07-06 22:50:00` in Paris time (UTC+2)
- The date would still be `2017-07-06`, but this is conceptually wrong

Near midnight, this would cause date to be off by one day:
```sql
-- Database value: 2017-07-06 23:30:00 (Paris)
-- CONVERT_TZ with 'UTC' to 'Europe/Paris': 2017-07-07 01:30:00 (Paris)
-- Date extracted: 2017-07-07 (WRONG! Should be 2017-07-06)
```

## The Fix: After the Fix

### Python Code

```python
from django.utils import timezone
import datetime

# Same code as before
dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50))

# Query with date lookup - NOW WORKS!
MyModel.objects.filter(my_datetime_field__date=dt.date()).exists()
# Returns: True (CORRECT!)
```

### Generated SQL (Fixed)

```sql
-- Query with date lookup (NOW CORRECT):
SELECT (1) AS `a` FROM `my_model`
WHERE DATE(`my_model`.`my_datetime_field`) = '2017-07-06'
LIMIT 1;
-- Returns: 1 (found)
```

### Why It Works Now

The fix:
1. Detects that database timezone (`'Europe/Paris'`) matches Django timezone (`'Europe/Paris'`)
2. Skips `CONVERT_TZ` entirely since no conversion is needed
3. Uses simple `DATE()` function directly on the field
4. This correctly extracts the date from the value as stored in the database

### When Timezones Differ

If Django timezone is `'America/New_York'` but database is still `'Europe/Paris'`:

```python
# settings.py
TIME_ZONE = 'America/New_York'  # Django app timezone
DATABASES = {
    'legacy': {
        'TIME_ZONE': 'Europe/Paris',  # Database timezone
    }
}
```

```sql
-- Now generates (CORRECT with conversion):
SELECT (1) AS `a` FROM `my_model`
WHERE DATE(CONVERT_TZ(`my_model`.`my_datetime_field`, 'Europe/Paris', 'America/New_York')) = '2017-07-06'
LIMIT 1;
```

This correctly:
1. Takes the value from database (in Paris time)
2. Converts it from `'Europe/Paris'` to `'America/New_York'`
3. Extracts the date in New York timezone
4. So `2017-07-06 20:50:00 CEST` (Paris) = `2017-07-06 14:50:00 EDT` (New York)
5. Date in both timezones is `2017-07-06` ✓

## Benefits of the Fix

### 1. Correctness
- Queries now return correct results
- Date boundaries are handled correctly
- No more off-by-one-day errors

### 2. Performance
- When timezones match, skips `CONVERT_TZ` entirely
- Simpler SQL is faster and more cache-friendly
- Doesn't require MySQL timezone tables when timezones match

### 3. Legacy Database Support
- Can now properly use Django's timezone support with legacy databases
- No need to migrate old data to UTC
- Each database connection can have its own timezone

## Migration Guide

If you were affected by this bug, here's what to check:

### 1. Review Database TIME_ZONE Settings

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        # Make sure TIME_ZONE matches how datetimes are stored
        'TIME_ZONE': 'Europe/Paris',  # or None for UTC
    }
}
```

### 2. Test Date Lookups

```python
# Test that date lookups work correctly
from django.utils import timezone
import datetime

# Create a test datetime
dt = timezone.make_aware(datetime.datetime(2017, 7, 6, 20, 50))

# Both should return the same results:
count1 = MyModel.objects.filter(my_datetime_field=dt).count()
count2 = MyModel.objects.filter(my_datetime_field__date=dt.date()).count()

assert count1 == count2, "Date lookup not working correctly!"
```

### 3. Check Queries Near Midnight

```python
# Create datetimes near midnight
dt_late = timezone.make_aware(datetime.datetime(2017, 7, 6, 23, 59, 59))
dt_early = timezone.make_aware(datetime.datetime(2017, 7, 7, 0, 0, 1))

# These should be on different dates
qs_6th = MyModel.objects.filter(my_datetime_field__date=dt_late.date())
qs_7th = MyModel.objects.filter(my_datetime_field__date=dt_early.date())

# They should not overlap
assert not set(qs_6th).intersection(set(qs_7th)), "Date boundary issue!"
```

## Conclusion

This fix ensures that Django's timezone-aware datetime operations respect the per-database `TIME_ZONE` setting, making it possible to work with legacy databases that store datetimes in non-UTC timezones while still using Django's timezone support features.
