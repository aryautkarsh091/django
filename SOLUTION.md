# Solution: Fix Django Model Save Behavior with Explicit PK and Default PK Field

## Problem
In Django 3.0+, when saving a model instance with an explicit pk value where the pk field has a default, Django incorrectly forces an INSERT instead of attempting an UPDATE first. This breaks backwards compatibility with Django 2.2 and causes issues with:
1. Updating existing objects by creating new instances with explicit pk values
2. Loading fixtures with explicit pk values multiple times

## Root Cause
The optimization added in ticket #29260 (lines 850-857 of `django/db/models/base.py`) was too broad. It forced an INSERT whenever:
- The instance was new (`_state.adding = True`)
- The pk field had a default

This optimization didn't distinguish between:
1. A pk that was auto-generated from the default (new object, should INSERT)
2. A pk that was explicitly provided by the user (might be updating existing object, should try UPDATE first)

## Solution
The fix adds tracking of whether the pk was explicitly set by the user:

1. **Added `pk_explicitly_set` flag to `ModelState`**: This flag tracks whether the pk value came from user input (args/kwargs) or from a default value.

2. **Set the flag in `Model.__init__`**: During model initialization, we track whether the pk field value came from:
   - Positional arguments (explicit)
   - Keyword arguments (explicit)
   - Default value (not explicit)

3. **Updated `_save_table` optimization logic**: The INSERT optimization now only applies when the pk was NOT explicitly set:
   ```python
   if (
       not force_insert and
       not self._state.pk_explicitly_set and  # NEW: Only optimize if pk from default
       self._state.adding and
       self._meta.pk.default and
       self._meta.pk.default is not NOT_PROVIDED
   ):
       force_insert = True
   ```

## Changes Made

### 1. `django/db/models/base.py` - ModelState class (line 393-404)
- Added `pk_explicitly_set = False` attribute to track if pk was user-provided

### 2. `django/db/models/base.py` - Model.__init__ (lines 429-504)
- Track when pk is set from positional args (lines 439-441)
- Track when pk is set from keyword args in kwargs-ready version (lines 450-452)
- Track when pk is set from kwargs vs default in field iteration (lines 462-493)

### 3. `django/db/models/base.py` - _save_table method (line 871)
- Changed condition from `not pk_is_set` to `not self._state.pk_explicitly_set`

### 4. `tests/basic/tests.py` - Added regression tests (lines 142-186)
- `test_save_primary_with_default_and_explicit_pk`: Tests UPDATE when pk is explicitly set
- `test_save_primary_with_default_and_explicit_pk_new_object`: Tests UPDATE-then-INSERT for new explicit pk

## Behavior After Fix

### Case 1: Create without explicit pk (optimization applies)
```python
obj = PrimaryKeyWithDefault()  # uuid gets default value
obj.save()  # Direct INSERT (1 query) - optimization works!
```

### Case 2: Create with explicit pk to update existing (no optimization)
```python
obj1 = PrimaryKeyWithDefault.objects.create()
obj2 = PrimaryKeyWithDefault(uuid=obj1.uuid)  # explicit pk
obj2.save()  # UPDATE attempt (1 query), succeeds - correct behavior!
```

### Case 3: Create with explicit pk that doesn't exist (no optimization)
```python
new_uuid = uuid4()
obj = PrimaryKeyWithDefault(uuid=new_uuid)  # explicit pk
obj.save()  # UPDATE attempt (0 rows), then INSERT (2 queries) - correct behavior!
```

## Testing
All existing tests pass, including:
- basic tests (59 tests)
- model_inheritance tests
- get_or_create tests
- bulk_create tests
- serializers tests (159 tests)
- fixtures tests

New regression tests added to ensure the fix works correctly.
