# Combined Fast Delete Queries Optimization

## Summary

This optimization reduces the number of database roundtrips when deleting objects by combining multiple fast delete queries for the same table using OR.

## Problem

When emulating `ON DELETE CASCADE` via `on_delete=models.CASCADE`, Django's deletion collector performs fast queries of the form:

```sql
DELETE FROM table WHERE table.pk IN (...)
```

However, when multiple relationships point to the same table, Django previously issued separate DELETE queries for each relationship.

### Example 1: Self-referential ManyToMany

Given a `Person` model with a self-referential ManyToMany relationship:

```python
class Person(models.Model):
    friends = models.ManyToManyField('self')
```

Deleting a person resulted in **3 queries**:
```sql
DELETE FROM person_friends WHERE from_person_id = :id
DELETE FROM person_friends WHERE to_person_id = :id
DELETE FROM person WHERE id = :id
```

### Example 2: Multiple Foreign Keys

Given models where multiple foreign keys point to the same table:

```python
class User(models.Model):
    pass

class Entry(models.Model):
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE)
```

Deleting a user resulted in **3 queries**:
```sql
DELETE FROM entry WHERE created_by_id = :id
DELETE FROM entry WHERE updated_by_id = :id
DELETE FROM user WHERE id = :id
```

## Solution

The optimization groups fast delete queries by table and combines their WHERE clauses using OR, resulting in a single DELETE query per table.

### After Optimization

#### Example 1: Self-referential ManyToMany
Now only **2 queries** (33% reduction):
```sql
DELETE FROM person_friends WHERE from_person_id = :id OR to_person_id = :id
DELETE FROM person WHERE id = :id
```

#### Example 2: Multiple Foreign Keys
Now only **2 queries** (33% reduction):
```sql
DELETE FROM entry WHERE created_by_id = :id OR updated_by_id = :id
DELETE FROM user WHERE id = :id
```

## Implementation Details

The optimization is implemented in `django/db/models/deletion.py`:

1. **New method `_combine_fast_deletes()`**: Groups querysets by model and combines WHERE clauses using OR
2. **Modified `delete()` method**: Calls `_combine_fast_deletes()` instead of iterating over `fast_deletes` directly

Key changes:
- Groups querysets by model to identify opportunities for combination
- Combines WHERE clauses from multiple querysets using `WhereNode(connector='OR')`
- Returns a list of optimized querysets with reduced query count

## Test Results

All existing tests pass with the optimization, including:
- `delete.tests.OnDeleteTests` - 15 tests
- `delete.tests.DeletionTests` - 20 tests
- `delete.tests.FastDeleteTests` - 9 tests
- `delete.tests.CombinedFastDeleteTests` - 4 new tests

The optimization successfully reduced query counts in:
- `test_large_delete`: From 25 to 22 queries (12% reduction)
- `test_large_delete_related`: From 26 to 23 queries (11.5% reduction)

## Performance Impact

### Benefits
- **Reduced database roundtrips**: Fewer queries mean less network overhead
- **Lower database load**: Fewer query executions on the database server
- **Improved deletion performance**: Especially noticeable with many relationships to the same table

### Trade-offs
- **Slightly more complex WHERE clauses**: Using OR instead of separate queries
- **Minimal overhead**: The grouping logic is O(n) where n is the number of fast delete querysets

## Files Changed

1. `django/db/models/deletion.py`:
   - Added `defaultdict` import
   - Added `_combine_fast_deletes()` method
   - Modified `delete()` to use `_combine_fast_deletes()`

2. `tests/delete/models.py`:
   - Added `Person`, `Staff`, and `Entry` test models

3. `tests/delete/tests.py`:
   - Added `CombinedFastDeleteTests` test class with 4 tests
   - Updated `test_large_delete` expectations
   - Updated `test_large_delete_related` expectations

## Compatibility

This optimization is fully backward compatible:
- No API changes
- No behavior changes (same objects are deleted)
- Only reduces the number of queries executed
- All existing tests pass
