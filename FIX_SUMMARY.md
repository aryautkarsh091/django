# Fix for Query.resolve_lookup_value List to Tuple Coercion Issue

## Problem Description

The issue was that `Query.resolve_lookup_value()` in `django/db/models/sql/query.py` was coercing all iterable input values (both lists and tuples) to tuples. This broke exact value queries for field types that depend on matching input types, such as `PickledField`.

### Original Code (Line 1076)
```python
value = tuple(resolved_values)
```

This always converted the result to a tuple, regardless of whether the input was a list or tuple.

## Root Cause

Changes introduced in ticket #30687 added support for resolving expressions within list/tuple values, but the implementation always returned a tuple, losing the original type information.

## Solution

Modified line 1079 to preserve the original iterable type:

```python
# Preserve the original type (list or tuple)
value = type(value)(resolved_values)
```

This change uses `type(value)` to construct the result with the same type as the input, ensuring:
- Lists remain lists
- Tuples remain tuples
- All expressions within the iterable are still properly resolved

## Impact

### What This Fixes
- Exact value queries with list values now work correctly
- Field types like `PickledField` that depend on type matching work as expected
- Lists and tuples maintain their distinct types through query processing

### Backward Compatibility
- The change is fully backward compatible
- All existing tests pass
- Tuple inputs continue to work exactly as before
- List inputs now work correctly instead of being silently converted to tuples

## Tests Added

Added comprehensive tests in `tests/queries/test_resolve_lookup_value.py`:
1. `test_resolve_lookup_value_preserves_list_type` - Verifies lists remain lists
2. `test_resolve_lookup_value_preserves_tuple_type` - Verifies tuples remain tuples
3. `test_resolve_lookup_value_with_expressions_in_list` - Tests expression resolution in lists
4. `test_resolve_lookup_value_with_expressions_in_tuple` - Tests expression resolution in tuples
5. `test_resolve_lookup_value_empty_list` - Tests empty list preservation
6. `test_resolve_lookup_value_empty_tuple` - Tests empty tuple preservation
7. `test_resolve_lookup_value_non_iterable` - Tests non-iterable values pass through

## Test Results

All tests pass successfully:
- ✅ New tests: 7/7 passed
- ✅ Existing query tests: All passed
- ✅ Lookup tests: All passed
- ✅ Expression tests: All passed
- ✅ Model field tests: All passed
- ✅ Aggregation tests: All passed
- ✅ Q object tests: All passed
- ✅ Basic tests: All passed

## Files Modified

1. `django/db/models/sql/query.py` - Line 1079: Changed from `tuple(resolved_values)` to `type(value)(resolved_values)`
2. `tests/queries/test_resolve_lookup_value.py` - New test file with 7 comprehensive test cases

## Usage Example

```python
from django.db.models.sql.query import Query
from myapp.models import MyModel

query = Query(MyModel)

# Lists are now preserved
list_value = [1, 2, 3]
result = query.resolve_lookup_value(list_value, can_reuse=None, allow_joins=True, simple_col=False)
assert isinstance(result, list)  # ✅ True (was failing before)

# Tuples continue to work as before
tuple_value = (1, 2, 3)
result = query.resolve_lookup_value(tuple_value, can_reuse=None, allow_joins=True, simple_col=False)
assert isinstance(result, tuple)  # ✅ True (worked before and still works)
```

## Conclusion

This fix ensures that `resolve_lookup_value` respects the type of iterable inputs, which is crucial for field types that perform exact type matching during query operations. The fix is minimal, focused, and maintains full backward compatibility while resolving the reported issue.
