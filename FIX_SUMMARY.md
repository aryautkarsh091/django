# Fix for Django Issue: Change in behaviour when saving a model instance with an explicit pk value if the pk field has a default

## Problem

In Django 3.0, when saving a model instance with an explicit pk value where the pk field has a default, Django incorrectly performs an INSERT instead of attempting an UPDATE first. This causes failures when:

1. Re-saving an existing object with a new instance that has the same pk
2. Loading fixtures multiple times with `loaddata` command

### Example

```python
from uuid import uuid4
from django.db import models

class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)

# Create first object
s0 = Sample.objects.create()

# This should UPDATE, not INSERT
s1 = Sample(pk=s0.pk, name='Test 1')
s1.save()  # FAILS with UNIQUE constraint error in Django 3.0+
```

## Root Cause

In Django 3.0, ticket #29260 introduced an optimization to skip the UPDATE attempt when saving a new instance with a pk field that has a default. However, the implementation didn't distinguish between:

1. A pk value that was auto-generated from the default (should skip UPDATE)
2. A pk value that was explicitly set by the user (should attempt UPDATE)

The problematic code in `_save_table`:

```python
# Skip an UPDATE when adding an instance and primary key has a default.
if (
    not force_insert and
    self._state.adding and
    self._meta.pk.default and
    self._meta.pk.default is not NOT_PROVIDED
):
    force_insert = True
```

This code always forced an INSERT for new instances with a pk default, regardless of whether the pk was explicitly set.

## Solution

The fix introduces a new flag `pk_set` in `ModelState` to track whether the primary key was explicitly set by the user during `__init__`:

### Changes Made

1. **Added `pk_set` flag to `ModelState`** (`django/db/models/base.py`, line 403):
   ```python
   class ModelState:
       ...
       # If true, the primary key was set explicitly by the user (not from a default).
       pk_set = False
   ```

2. **Set the flag in `Model.__init__`** (lines 420-428):
   ```python
   # Track if pk is explicitly set
   pk_field = opts.pk
   self._state.pk_set = bool(
       pk_field.attname in kwargs or
       pk_field.name in kwargs or
       'pk' in kwargs or
       (args and len(args) > 0 and opts.concrete_fields and
        opts.concrete_fields[0] == pk_field)
   )
   ```

3. **Set the flag for database-loaded instances** (`from_db` method, line 529):
   ```python
   # pk_set should be True for instances loaded from the database
   # since they have an explicit pk value from the database
   new._state.pk_set = True
   ```

4. **Updated the condition in `_save_table`** (line 865):
   ```python
   # Skip an UPDATE when adding an instance and primary key has a default.
   if (
       not force_insert and
       self._state.adding and
       not self._state.pk_set and  # NEW: Check if pk was explicitly set
       self._meta.pk.default and
       self._meta.pk.default is not NOT_PROVIDED
   ):
       force_insert = True
   ```

## Behavior After Fix

- **New instance without explicit pk**: Skips UPDATE, goes straight to INSERT (1 query) - optimized
- **New instance with explicit pk**: Attempts UPDATE first, then INSERT if needed (1-2 queries) - correct behavior
- **Instance loaded from database**: Always attempts UPDATE (1 query) - existing behavior preserved

## Tests Added

Added comprehensive tests in `tests/basic/tests.py`:

1. `test_save_primary_with_default`: Verifies optimization still works (1 INSERT query)
2. `test_save_primary_with_default_and_explicit_pk`: Tests UPDATE when pk exists (1 UPDATE query)
3. `test_save_primary_with_default_and_explicit_pk_new`: Tests UPDATE+INSERT for new pk (2 queries)

## Backward Compatibility

This fix restores the Django 2.2 behavior for the specific case of explicit pk values, while maintaining the optimization introduced in Django 3.0 for auto-generated pk values. All existing tests pass.
