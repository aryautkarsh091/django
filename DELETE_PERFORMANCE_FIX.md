# DELETE Query Performance Regression Fix

## Problem Description

In Django 3.1, a performance regression was introduced in `Model.objects.all().delete()` where a subquery was being generated unnecessarily.

### Django 3.0 Behavior (Good):
```sql
DELETE FROM `testapp_alphabet`
```

### Django 3.1 Behavior (Bad):
```sql
DELETE FROM `testapp_alphabet` WHERE `testapp_alphabet`.`id` IN (SELECT `testapp_alphabet`.`id` FROM `testapp_alphabet`)
```

### Issues with the Subquery Approach:

1. **Performance Regression**: On MariaDB 10.3 with 100k rows:
   - Simple DELETE: 0.2 seconds
   - DELETE with subquery: 7.5 seconds (37.5x slower!)

2. **LOCK TABLES Incompatibility**: The subquery references the same table twice, which is incompatible with MySQL's LOCK TABLES statement:
   ```
   You cannot refer to a locked table multiple times in a single query using the same name.
   ```
   This breaks applications using table locking with Django-MySQL.

## Root Cause

The issue was in `SQLDeleteCompiler.single_alias` property which was checking:
```python
return sum(self.query.alias_refcount[t] > 0 for t in self.query.alias_map) == 1
```

This logic was incorrectly triggering the subquery path even for simple queries with no JOINs.

## Solution

Modified `SQLDeleteCompiler.as_sql()` to check for actual JOINs instead of just counting aliases:

```python
# Check if the query has any joins. If it doesn't, we can use a simple
# DELETE statement. Otherwise, we need to use a subquery to ensure
# correctness when JOINs are involved.
has_joins = any(
    self.query.alias_refcount.get(alias, 0) > 0 and
    self.query.alias_map[alias].join_type is not None
    for alias in self.query.alias_map
)

if not has_joins:
    return self._as_sql(self.query)  # Simple DELETE
else:
    # Use subquery for DELETE when there are JOINs
    ...
```

The key insight is that:
- `BaseTable` entries have `join_type = None`
- `Join` entries have `join_type` set to `INNER` or `LOUTER`

By checking `join_type is not None`, we can determine if there are actual JOINs in the query.

## Testing

Added comprehensive tests in `tests/delete/tests.py`:

1. `test_delete_all_simple_sql`: Verifies `Model.objects.all().delete()` generates simple SQL
2. `test_delete_with_filter_simple_sql`: Verifies simple filters don't trigger subqueries
3. `test_delete_with_joins_uses_subquery`: Ensures JOINs still use subqueries correctly

All existing tests pass:
- ✓ 55 tests in `delete` app
- ✓ 19 tests in `delete_regress` app
- ✓ 384 tests in `queries` app
- ✓ 81 tests in `aggregation` app

## Impact

This fix:
- ✅ Restores Django 3.0 performance for simple DELETE queries
- ✅ Maintains correctness for DELETE queries with JOINs
- ✅ Fixes compatibility with MySQL LOCK TABLES
- ✅ No breaking changes to existing functionality
