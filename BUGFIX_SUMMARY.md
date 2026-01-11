# Bug Fix: bulk_create batch_size Parameter Override Issue

## Summary

Fixed a bug where the `bulk_create` method's `batch_size` parameter was overriding the database backend's compatible batch size calculation, potentially exceeding database-specific limits (e.g., SQLite's 999 variable limit).

## Issue Reference

As reported in the Django ticket, the `bulk_create` method at line 1197 (now 1212) was not properly respecting the maximum batch size returned by `ops.bulk_batch_size()`, unlike the `bulk_update` method which correctly used the minimum of the user-provided batch_size and the database's limit.

## Changes Made

### 1. Core Fix in `django/db/models/query.py`

**Location**: `_batched_insert` method (lines 1212-1213)

**Before**:
```python
batch_size = (batch_size or max(ops.bulk_batch_size(fields, objs), 1))
```

**After**:
```python
max_batch_size = max(ops.bulk_batch_size(fields, objs), 1)
batch_size = min(batch_size, max_batch_size) if batch_size else max_batch_size
```

**Rationale**: This change makes `bulk_create` consistent with `bulk_update` (line 523), ensuring that when a user-provided `batch_size` exceeds the database's maximum, the smaller value is used.

### 2. Tests Added in `tests/bulk_create/tests.py`

Added two comprehensive tests:

1. **`test_explicit_batch_size_respects_max_batch_size`** (lines 217-234)
   - Verifies that a large batch_size doesn't exceed the backend's limit
   - Tests with `batch_size = max_batch_size * 2`

2. **`test_batch_size_with_min_logic`** (lines 236-256)
   - Tests the min logic with various batch sizes
   - Ensures consistency with bulk_update behavior

## Test Results

✅ All 28 bulk_create tests pass
✅ All 24 bulk_update tests pass
✅ Total: 52 tests passing

## Benefits

1. **Safety**: Prevents exceeding database-specific limits
2. **Consistency**: `bulk_create` now matches `bulk_update` behavior
3. **Backward Compatibility**: Valid use cases continue to work correctly
4. **Database Support**: Properly handles limits for:
   - SQLite (999 variable limit, 500 compound SELECT limit)
   - Oracle (and other database-specific constraints)

## Example Use Case

### Before (Bug):
```python
# Could fail if SQLite's limit is 499 but user requests 1000
TwoFields.objects.bulk_create(objs, batch_size=1000)  # ❌ May exceed limit
```

### After (Fixed):
```python
# Automatically uses min(1000, backend_limit)
TwoFields.objects.bulk_create(objs, batch_size=1000)  # ✅ Safe
```

## Implementation Details

The fix implements the same pattern used in `bulk_update`:
- Calculate `max_batch_size` from the database backend
- If `batch_size` is provided: use `min(batch_size, max_batch_size)`
- If `batch_size` is None: use `max_batch_size`

This ensures that database limits are always respected while still allowing users to specify smaller batch sizes for performance tuning.
