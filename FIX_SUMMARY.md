# Fix for Django Model Save Behavior with Explicit PK Values

## Issue Description

In Django 3.0+, when saving a model instance with an explicitly set primary key value where the PK field has a default, the behavior changed to always attempt an INSERT instead of trying an UPDATE first. This caused IntegrityError when trying to update existing records.

### Example of the Bug

```python
from uuid import uuid4
from django.db import models

class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)

# In Django 2.2 and earlier, this would work:
s0 = Sample.objects.create()
s1 = Sample(pk=s0.pk, name='Test 1')  # Explicit pk
s1.save()  # Would do UPDATE

# In Django 3.0+, this would fail with IntegrityError:
# The save() would try INSERT instead of UPDATE
```

This also affected the `loaddata` management command when loading fixtures with explicit pk values multiple times.

## Root Cause

The issue was introduced in Django 3.0 with an optimization that skips the UPDATE query when:
1. The model instance is new (`_state.adding == True`)
2. The PK field has a default value

The optimization was too aggressive - it didn't distinguish between:
- A PK value obtained from the default (new record)
- A PK value explicitly set by the user (potentially existing record)

## Solution

The fix tracks whether the primary key was explicitly provided by the user during model initialization, using a new `_state.pk_explicitly_provided` flag.

### Changes Made

1. **django/db/models/base.py - Model.__init__()**: Added tracking to set `_state.pk_explicitly_provided = True` when the PK is provided via kwargs or args (lines 418, 440, 451, 469, 473, 476, 483)

2. **django/db/models/base.py - Model._save_table()**: Modified the force_insert logic to check `_state.pk_explicitly_provided` instead of checking if PK was set before save (line 872)

### Key Logic

```python
# In __init__, track if PK was explicitly provided
if field.primary_key:
    self._state.pk_explicitly_provided = True

# In _save_table, only force INSERT if PK wasn't explicitly provided
if (
    not force_insert and
    self._state.adding and
    not getattr(self._state, 'pk_explicitly_provided', False) and  # NEW CHECK
    self._meta.pk.default and
    self._meta.pk.default is not NOT_PROVIDED
):
    force_insert = True
```

## Behavior After Fix

### Case 1: Explicit PK (User-provided)
```python
s0 = Sample.objects.create()
s1 = Sample(pk=s0.pk, name='Test 1')  # pk_explicitly_provided = True
s1.save()
# Result: Attempts UPDATE first (as expected), falls back to INSERT if not found
```

### Case 2: No Explicit PK (Default-generated)
```python
s2 = Sample(name='Test 2')  # pk_explicitly_provided = False, default UUID generated
s2.save()
# Result: Skips UPDATE, goes straight to INSERT (optimization preserved)
```

## Tests Added

Added `test_save_with_explicit_pk_and_default()` in `tests/basic/tests.py` to verify that:
1. Saving a model with an explicit PK that already exists performs an UPDATE
2. Only one record exists after the operation (no IntegrityError)

## Tests Verified

All 58 tests in the `basic` test suite pass, including:
- `test_save_primary_with_default` - Ensures optimization still works for new instances
- `test_save_with_explicit_pk_and_default` - Ensures explicit PK values work correctly

## Backward Compatibility

This fix restores Django 2.2 behavior for explicitly-provided PK values while preserving the 3.0+ optimization for default-generated PK values. No breaking changes to existing APIs.
