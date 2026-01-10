# Fix Summary: Save Behavior with Explicit PK Values When PK Field Has Default

## Problem

In Django 3.0, a behavior change was introduced as an optimization for models where the primary key field has a default value (e.g., `UUIDField(primary_key=True, default=uuid.uuid4)`). The optimization skips the UPDATE query and goes directly to INSERT when saving a new instance.

However, this optimization was too broad and didn't distinguish between:
1. **Implicitly generated pk** (from default): `Sample()` → pk auto-generated
2. **Explicitly set pk**: `Sample(pk=existing_pk)` → pk provided by user

### Issue Example

```python
from uuid import uuid4
from django.db import models

class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)

# Create an instance
s0 = Sample.objects.create()

# Try to update it with explicit pk
s1 = Sample(pk=s0.pk, name='Test 1')
s1.save()  # In Django 3.0: raises IntegrityError (tries INSERT only)
           # In Django 2.2: works (tries UPDATE, then INSERT if needed)
```

This also affected the `loaddata` management command when loading fixtures with explicit pk values multiple times.

## Solution

The fix introduces a new flag `pk_explicitly_set` in the `ModelState` class to track whether the primary key was explicitly provided by the user during instance initialization.

### Changes Made

1. **Added `pk_explicitly_set` flag to `ModelState`** (`django/db/models/base.py`):
   - New boolean attribute to track if pk was explicitly set
   - Defaults to `False`

2. **Updated `Model.__init__()` to track explicit pk values** (`django/db/models/base.py`):
   - When pk is provided via positional args: set `pk_explicitly_set = True`
   - When pk is provided via kwargs: set `pk_explicitly_set = True`
   - When pk is generated from default: `pk_explicitly_set` remains `False`

3. **Updated `Model._save_table()` optimization condition** (`django/db/models/base.py`):
   - Changed condition from checking if pk field has a default
   - To checking if pk field has a default **AND** pk was not explicitly set
   - This preserves the optimization for new instances while allowing UPDATE attempts for explicitly set pks

### Code Changes

```python
# In ModelState class:
pk_explicitly_set = False  # Track if pk was explicitly provided

# In Model.__init__():
# When pk is in args or kwargs:
if field.primary_key:
    self._state.pk_explicitly_set = True

# In Model._save_table():
if (
    not force_insert and
    not self._state.pk_explicitly_set and  # Changed from: not pk_is_set_on_save
    self._state.adding and
    self._meta.pk.default and
    self._meta.pk.default is not NOT_PROVIDED
):
    force_insert = True
```

## Behavior After Fix

### Case 1: New instance without explicit pk (optimization preserved)
```python
s = Sample()  # pk auto-generated from default
s.save()      # Only 1 query: INSERT (no UPDATE attempt)
```

### Case 2: New instance with explicit pk (bug fixed)
```python
s = Sample(pk=existing_pk, name='Updated')
s.save()  # 2 queries: UPDATE attempt, then INSERT if no rows updated
```

### Case 3: Instance loaded from database (unchanged)
```python
s = Sample.objects.get(pk=some_pk)
s.name = 'Updated'
s.save()  # UPDATE (pk_explicitly_set=True, but adding=False, so optimization doesn't apply)
```

## Tests

Added comprehensive regression tests in `tests/basic/test_explicit_pk_with_default.py`:

1. `test_save_with_explicit_pk_updates_existing_record`: Verifies that explicitly setting an existing pk results in UPDATE
2. `test_save_without_explicit_pk_uses_optimization`: Verifies the optimization still works for new instances
3. `test_save_with_new_explicit_pk_inserts`: Verifies new explicit pks are inserted correctly

All existing tests continue to pass, including:
- `basic.tests.ModelInstanceCreationTests.test_save_primary_with_default` (optimization test)
- `force_insert_update` tests
- `fixtures` tests
- `model_fields.test_uuid` tests

## Backward Compatibility

This fix restores Django 2.2 behavior for explicitly set pk values while preserving the Django 3.0 optimization for auto-generated pk values. It's fully backward compatible and fixes the regression introduced in Django 3.0.
