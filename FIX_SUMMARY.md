# Fix for Migration Crash When Deleting index_together with unique_together

## Problem

When a Django model has both `index_together` and `unique_together` defined on the same fields, attempting to remove `index_together` via a migration would crash with:

```
ValueError: Found wrong number (2) of constraints for <table>(<columns>)
```

This occurred because:
1. The `alter_index_together` method calls `_delete_composed_index` with `{'index': True}` to find and delete the index
2. In databases, unique constraints are typically implemented as unique indexes, so they also have `index=True`
3. The `_constraint_names` method would find BOTH the regular index AND the unique constraint
4. `_delete_composed_index` expected exactly 1 constraint and raised a ValueError when it found 2

## Solution

The fix is simple: when deleting an `index_together`, explicitly exclude unique constraints by passing `{'index': True, 'unique': False}` instead of just `{'index': True}`.

### Changed File

**django/db/backends/base/schema.py** - Line 396

Changed from:
```python
self._delete_composed_index(model, fields, {'index': True}, self.sql_delete_index)
```

To:
```python
self._delete_composed_index(model, fields, {'index': True, 'unique': False}, self.sql_delete_index)
```

This ensures that when looking for an index to delete, we only find regular indexes and not unique constraints.

## Test Cases

Added comprehensive test cases in `tests/schema/tests.py`:

1. **test_remove_index_together_with_unique_together**: Tests that removing `index_together` works correctly when `unique_together` exists on the same fields
2. **test_remove_unique_together_with_index_together**: Tests that removing `unique_together` works correctly when `index_together` exists on the same fields

Also added a new test model `AuthorWithIndexAndUnique` in `tests/schema/models.py` that has both `index_together` and `unique_together` on the same fields.

## Backward Compatibility

This change is fully backward compatible:
- All existing schema tests pass
- The change makes the behavior more specific and correct
- No changes to public APIs
- MySQL backend override continues to work correctly

## Use Cases Fixed

This fix resolves the following scenarios:

1. Removing `index_together` when `unique_together` exists (main issue)
2. Refactoring from `index_together` to the newer `Meta.indexes` feature
3. Any migration that needs to delete an index when a unique constraint exists on the same columns
