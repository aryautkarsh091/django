# Bug Fix Summary: PK Not Cleared After Fast Delete

## Issue Description
When calling `delete()` on a model instance without any dependencies, Django uses a fast-delete optimization path that skips clearing the primary key (PK) on the instance. This is inconsistent with the normal delete behavior where the PK is set to `None` after deletion.

## Root Cause
In `django/db/models/deletion.py`, the `Collector.delete()` method has two code paths:

1. **Fast Delete Path (lines 274-281)**: Optimized for single instances with no dependencies
   - Deletes the instance from the database
   - Returns immediately **without** clearing the PK

2. **Normal Delete Path (lines 282-327)**: For instances with dependencies or multiple instances
   - Deletes instances from the database
   - Clears PKs to `None` (lines 324-326)

## The Fix
Added a single line to the fast delete path to clear the instance's PK before returning:

```python
# Line 280 in django/db/models/deletion.py
setattr(instance, model._meta.pk.attname, None)
```

This ensures consistency between both delete paths.

## Location
**File**: `django/db/models/deletion.py`
**Line**: 280 (added)
**Method**: `Collector.delete()`

## Changes Made

### Before (Lines 274-281):
```python
# Optimize for the case with a single obj and no dependencies
if len(self.data) == 1 and len(instances) == 1:
    instance = list(instances)[0]
    if self.can_fast_delete(instance):
        with transaction.mark_for_rollback_on_error():
            count = sql.DeleteQuery(model).delete_batch([instance.pk], self.using)
        return count, {model._meta.label: count}
```

### After (Lines 274-281):
```python
# Optimize for the case with a single obj and no dependencies
if len(self.data) == 1 and len(instances) == 1:
    instance = list(instances)[0]
    if self.can_fast_delete(instance):
        with transaction.mark_for_rollback_on_error():
            count = sql.DeleteQuery(model).delete_batch([instance.pk], self.using)
        setattr(instance, model._meta.pk.attname, None)  # NEW LINE
        return count, {model._meta.label: count}
```

## Test Coverage

### New Test Added
Added `test_fast_delete_instance_set_pk_to_none` to `tests/delete/tests.py` in the `FastDeleteTests` class:

```python
def test_fast_delete_instance_set_pk_to_none(self):
    """
    Test that fast delete (delete on a single model instance with no
    dependencies) sets the instance's PK to None.
    """
    # User model has no dependencies that would prevent fast delete
    u = User.objects.create()
    u.delete()
    self.assertIsNone(u.pk)
```

### Test Results
- **New test**: ✅ PASS
- **All delete tests** (42 tests): ✅ PASS (1 skipped)
- **All delete_regress tests** (19 tests): ✅ PASS (2 skipped)
- **Related test suites** (model_forms, save_delete_hooks): ✅ PASS

## Behavior Example

### Before the Fix:
```python
user = User.objects.create()
print(user.pk)  # Output: 1

user.delete()
print(user.pk)  # Output: 1 (BUG: Should be None!)
```

### After the Fix:
```python
user = User.objects.create()
print(user.pk)  # Output: 1

user.delete()
print(user.pk)  # Output: None (CORRECT!)
```

## Impact
- **Backwards Compatibility**: ✅ Safe - Makes behavior more consistent
- **Performance**: ✅ No impact - Single setattr operation
- **Existing Tests**: ✅ All pass - No regressions
- **Code Consistency**: ✅ Improved - Both delete paths now behave identically

## Related Code
The fix mirrors the behavior in the normal delete path (lines 324-326):
```python
for model, instances in self.data.items():
    for instance in instances:
        setattr(instance, model._meta.pk.attname, None)
```
