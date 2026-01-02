# Fast Delete Query Combination Optimization

## Summary

This optimization reduces the number of database queries when performing CASCADE deletions by combining multiple fast delete queries targeting the same table into a single query using OR conditions.

## Problem

When emulating `ON DELETE CASCADE` via `on_delete=models.CASCADE`, Django's `deletion.Collector` performs fast delete queries (DELETE FROM table WHERE table.pk IN ...) for related objects. However, when multiple relationships exist to the same table, each relationship would result in a separate DELETE query.

### Example Scenarios

#### 1. ManyToManyField to self (Person with friends)
```python
class Person(models.Model):
    friends = models.ManyToManyField('self')
```

**Before:**
```sql
DELETE FROM person_friends WHERE from_person_id = :id;
DELETE FROM person_friends WHERE to_person_id = :id;
DELETE FROM person WHERE id = :id;
```
Total: 3 queries

**After:**
```sql
DELETE FROM person_friends WHERE from_person_id = :id OR to_person_id = :id;
DELETE FROM person WHERE id = :id;
```
Total: 2 queries (33% reduction!)

#### 2. Multiple ForeignKeys to the same model (Entry with created_by and updated_by)
```python
class User(models.Model):
    pass

class Entry(models.Model):
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE)
```

**Before:**
```sql
DELETE FROM entry WHERE created_by_id = :id;
DELETE FROM entry WHERE updated_by_id = :id;
DELETE FROM user WHERE id = :id;
```
Total: 3 queries

**After:**
```sql
DELETE FROM entry WHERE created_by_id = :id OR updated_by_id = :id;
DELETE FROM user WHERE id = :id;
```
Total: 2 queries (33% reduction!)

## Implementation

### Changes to `django/db/models/deletion.py`

1. **Added imports:**
   - `defaultdict` from `collections`
   - `Q` from `django.db.models.query_utils`

2. **Added `_group_fast_deletes_by_table()` method:**
   - Groups fast_deletes by (model, db_table) to identify queries targeting the same table
   - Returns a dictionary mapping to lists of querysets

3. **Modified the `delete()` method:**
   - Calls `_group_fast_deletes_by_table()` to group queries
   - For single querysets per table: executes directly (no change)
   - For multiple querysets per table: combines them using the `|` operator (OR)
   - Executes the combined queryset as a single DELETE query

### Key Code Changes

```python
# Group fast deletes by table
grouped_fast_deletes = self._group_fast_deletes_by_table()
for (model, db_table), querysets in grouped_fast_deletes.items():
    if len(querysets) == 1:
        # Single queryset - use it directly
        count = querysets[0]._raw_delete(using=self.using)
        deleted_counter[model._meta.label] += count
    else:
        # Multiple querysets for the same table - combine with OR
        combined_qs = model._base_manager.using(self.using).none()

        # Combine WHERE clauses from all querysets using OR
        for qs in querysets:
            combined_qs = combined_qs | qs

        # Execute the combined delete
        count = combined_qs._raw_delete(using=self.using)
        deleted_counter[model._meta.label] += count
```

## Test Coverage

### New Test Cases

1. **`test_fast_delete_combined_m2m_self`**
   - Tests ManyToManyField self-referencing optimization
   - Verifies query count reduction from 3 to 2
   - Ensures all related objects are properly deleted

2. **`test_fast_delete_combined_multiple_fk`**
   - Tests multiple ForeignKey optimization
   - Verifies query count reduction from 3 to 2
   - Ensures all related entries are properly deleted

### Updated Test Cases

- **`test_large_delete`**: Updated to reflect combined fast deletes
- **`test_large_delete_related`**: Updated to reflect the optimization in batched operations

### Test Results

All existing tests pass, including:
- `delete` test suite: ✓ OK (skipped=1)
- `delete_regress` test suite: ✓ OK (skipped=3)
- New optimization tests: ✓ OK

## Benefits

1. **Reduced Database Roundtrips:** Fewer queries mean less network overhead
2. **Improved Performance:** Especially beneficial for large-scale deletions
3. **Backward Compatible:** No API changes, works transparently
4. **Optimizes Common Patterns:**
   - Self-referencing ManyToMany relationships
   - Multiple ForeignKeys to the same model
   - Batched deletion operations

## Performance Impact

For models with N relationships to the same table:
- **Before:** N separate DELETE queries
- **After:** 1 combined DELETE query with OR conditions
- **Query reduction:** (N-1) / N * 100%

Examples:
- 2 relationships: 50% reduction
- 3 relationships: 67% reduction
- 4 relationships: 75% reduction

## SQL Examples

### Generated SQL (Person.friends example)

**Before optimization:**
```sql
DELETE FROM "person_friends"
WHERE "from_person_id" IN (1, 2, 3, ...);

DELETE FROM "person_friends"
WHERE "to_person_id" IN (1, 2, 3, ...);
```

**After optimization:**
```sql
DELETE FROM "person_friends"
WHERE ("from_person_id" IN (1, 2, 3, ...)
       OR "to_person_id" IN (1, 2, 3, ...));
```

## Compatibility

- Works with all Django-supported databases
- No breaking changes to existing code
- Transparent optimization (no user code changes required)
- Maintains proper transaction semantics
- Respects database constraints and cascades

## Future Enhancements

Potential areas for further optimization:
1. Combine DELETE queries across different tables in a transaction
2. Optimize WHERE condition generation for very large IN clauses
3. Add configuration option to control batching behavior
