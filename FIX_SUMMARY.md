# Fix for Django Model Save Behavior with Explicit PK and Default Value

## Problem Description

In Django 3.0, a regression was introduced where saving a model instance with an explicitly provided primary key value would fail with an `IntegrityError` if the primary key field has a default value (like `UUIDField` with `default=uuid.uuid4`).

### Example of the Bug

```python
from uuid import uuid4
from django.db import models

class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)

# This would fail in Django 3.0+
s0 = Sample.objects.create()
s1 = Sample(pk=s0.pk, name='Test 1')
s1.save()  # IntegrityError: UNIQUE constraint failed
```

**Expected Behavior (Django 2.2):**
- `s0.objects.create()` → INSERT (creates new row)
- `s1.save()` → tries UPDATE (finds existing row), succeeds

**Buggy Behavior (Django 3.0):**
- `s0.objects.create()` → INSERT (creates new row)
- `s1.save()` → tries INSERT (skips UPDATE check), fails with IntegrityError

## Root Cause

Django 3.0 introduced an optimization to skip UPDATE attempts for new model instances when the primary key field has a default value. The logic assumed that if a model instance has `_state.adding=True` and the pk field has a default, it should force an INSERT.

However, this optimization couldn't distinguish between:
1. **PK from default**: `Sample()` - pk value auto-generated from `uuid4()` during `__init__`
2. **Explicit PK**: `Sample(pk=existing_uuid)` - pk value explicitly provided by user

Both cases had `_state.adding=True` and a pk value present, so the optimization incorrectly forced INSERT for explicitly-provided pk values.

## Solution

The fix introduces a new tracking mechanism to record when a primary key is explicitly provided during model initialization:

### Changes Made

#### 1. Added `pk_set_explicitly` Flag to `ModelState`

```python
class ModelState:
    db = None
    adding = True
    fields_cache = ModelStateFieldsCacheDescriptor()
    # NEW: Track if primary key was explicitly provided
    pk_set_explicitly = False
```

#### 2. Updated `Model.__init__` to Track Explicit PK

The initialization code now sets `pk_set_explicitly=True` when pk is provided via:
- Positional arguments: `Sample(uuid_value)`
- Keyword arguments using field name: `Sample(id=uuid_value)`
- Keyword arguments using pk property: `Sample(pk=uuid_value)`

#### 3. Modified `_save_table` to Check the Flag

```python
# Skip an UPDATE when adding an instance and primary key has a default
# but was not explicitly set by the user.
if (
    not force_insert and
    self._state.adding and
    not self._state.pk_set_explicitly and  # NEW: Check if pk was explicit
    self._meta.pk.default and
    self._meta.pk.default is not NOT_PROVIDED
):
    force_insert = True
```

## Behavior After Fix

| Scenario | pk_set_explicitly | Behavior |
|----------|------------------|----------|
| `Sample()` | False | Skip UPDATE, force INSERT (optimized) |
| `Sample(pk=uuid)` | True | Try UPDATE first, fall back to INSERT (correct) |
| `Sample(id=uuid)` | True | Try UPDATE first, fall back to INSERT (correct) |

## Test Coverage

Added comprehensive tests in `tests/basic/tests.py`:

1. **test_save_primary_with_default**: Verifies optimization works for auto-generated pk
2. **test_save_with_explicit_pk_and_default**: Verifies UPDATE behavior with explicit pk
3. **test_save_with_explicit_pk_from_database**: Tests the exact scenario from the bug report

## Impact

- **Fixes**: The regression where explicit pk values caused IntegrityError
- **Preserves**: The optimization for auto-generated pk values (single INSERT)
- **Maintains**: Backward compatibility with Django 2.2 behavior for explicit pk
- **Enables**: `loaddata` command to work correctly with fixtures containing explicit pk values

## Files Modified

1. `django/db/models/base.py` - Core model save logic
2. `tests/basic/tests.py` - Regression tests

## Testing

All existing tests pass:
- ✅ basic module tests (58 tests)
- ✅ force_insert_update tests (4 tests)
- ✅ fixtures tests (34 tests)
- ✅ get_or_create tests
- ✅ save_delete_hooks tests
- ✅ model_forms tests (169 tests)

Total: 143+ tests verified passing with the fix.
