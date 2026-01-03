# Bug Fix: Self-Referencing Foreign Key Ordering Issue

## Problem Description
When ordering by a self-referencing foreign key's `_id` field (e.g., `order_by('record__root_id')`), Django incorrectly:
1. Applied the related model's default ordering (e.g., DESC instead of the expected ASC)
2. Created an unnecessary extra LEFT OUTER JOIN

## Root Cause
In `django/db/models/sql/compiler.py`, the `find_ordering_name` method checks whether to apply a related model's default ordering. The condition compared the full lookup path (e.g., `'record__root_id'`) with the field's `attname` (e.g., `'root_id'`), causing a mismatch.

```python
# OLD CODE (line 730):
if field.is_relation and opts.ordering and getattr(field, 'attname', None) != name and name != 'pk':
```

Here, `name` is the full path `'record__root_id'`, while `field.attname` is just `'root_id'`. This comparison incorrectly evaluated to True, triggering the application of default ordering.

## Solution
Changed the comparison to use only the last piece of the lookup path:

```python
# NEW CODE (line 731):
if field.is_relation and opts.ordering and getattr(field, 'attname', None) != pieces[-1] and pieces[-1] != 'pk':
```

Now `pieces[-1]` correctly contains `'root_id'`, matching `field.attname`, preventing unwanted default ordering application.

## Test Cases
Added comprehensive test cases in `tests/ordering/tests.py`:

1. **test_order_by_self_referencing_fk_id_field**: Verifies that `order_by('self_ref__parent_id')` produces:
   - Only 1 JOIN (not 2)
   - ASC ordering (not DESC from model's default ordering)

2. **test_order_by_self_referencing_fk_full_path**: Verifies the workaround `order_by('self_ref__parent__id')` still works correctly

3. **test_order_by_self_referencing_fk_id_desc**: Verifies explicit DESC ordering works: `order_by('-self_ref__parent_id')`

4. **test_order_by_self_referencing_fk_without_id_suffix**: Verifies that `order_by('self_ref__parent')` (without `_id`) still applies default ordering as expected

## Example Queries

### Before Fix:
```sql
-- order_by('record__root_id')
SELECT ... FROM twomodel
INNER JOIN onemodel ON (twomodel.record_id = onemodel.id)
LEFT OUTER JOIN onemodel T3 ON (onemodel.root_id = T3.id)  -- Extra join!
WHERE onemodel.oneval IN (1, 2)
ORDER BY T3.id DESC  -- Wrong ordering!
```

### After Fix:
```sql
-- order_by('record__root_id')
SELECT ... FROM twomodel
INNER JOIN onemodel ON (twomodel.record_id = onemodel.id)
WHERE onemodel.oneval IN (1, 2)
ORDER BY onemodel.root_id ASC  -- Correct!
```

## Impact
- **Backward Compatible**: The fix only affects the specific case where ordering by a `_id` field incorrectly applied default ordering
- **Performance**: Eliminates unnecessary JOINs in self-referencing FK scenarios
- **All Tests Pass**: Verified with ordering, queries, aggregation, foreign_object, and select_related test suites
