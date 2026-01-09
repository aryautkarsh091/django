# Fix for order_by() Crash When Meta.ordering Contains Expressions

## Issue Description
When a model has expressions (like `F()` or `OrderBy()`) in its `Meta.ordering`, querying a model that orders by a foreign key to that model would crash with:
```
TypeError: 'OrderBy' object is not subscriptable
```

This occurred because the `get_order_dir()` function expected a string and tried to access `field[0]`, but received an expression object instead.

## Root Cause
The bug was in the `find_ordering_name()` method in `django/db/models/sql/compiler.py`. When following a foreign key relationship, the method recursively processes the related model's `Meta.ordering`. However, it didn't check if items in that ordering were expression objects before passing them to `get_order_dir()`, which expects strings.

The problematic code path:
1. Query `ReferenceWithExprOrdering.objects.all()` which has `ordering = ('article',)`
2. Follow the FK to `Article` model which has expressions in `Meta.ordering`:
   - `models.F('author__name').asc()`
   - `OrderBy(models.F('second_author__name'))`
3. Try to process these expressions as strings → crash at `get_order_dir()`

## Solution
Modified `find_ordering_name()` to skip expression objects when iterating over a related model's `Meta.ordering`. Expressions in a model's `Meta.ordering` are relative to that model and cannot be used when ordering by a foreign key to that model from another model.

### Changes Made
File: `django/db/models/sql/compiler.py`
- Added check in `find_ordering_name()` to skip items with `resolve_expression` attribute
- These expression objects are only meaningful when directly querying the model, not when ordering by a FK to it

## Test Cases Added
File: `tests/ordering/tests.py`
1. `test_order_by_fk_with_expression_ordering()`: Tests ordering by a FK where the related model has expressions in Meta.ordering
2. `test_child_model_with_parent_expression_ordering()`: Tests multi-table inheritance with parent having expression ordering

File: `tests/ordering/models.py`
- Added `ChildArticle` model for multi-table inheritance testing
- Added `ReferenceWithExprOrdering` model for FK ordering testing

## Testing Results
- All 28 ordering tests pass
- 540+ related tests (queries, expressions, model_inheritance) pass
- Admin changelist tests pass
- No regressions detected

## Why This Fix Is Correct
When ordering by a foreign key field (e.g., `ordering = ('article',)`), Django follows the FK to apply the related model's default ordering. However, expression objects in `Meta.ordering` reference fields relative to that model. When applied in the context of the referencing model, these field names don't exist, causing resolution errors.

For example:
- `Article` has `F('author__name')` in its ordering
- `ReferenceWithExprOrdering` orders by `'article'`
- When Django tries to apply Article's ordering, it attempts to resolve `'author__name'` on ReferenceWithExprOrdering, which doesn't have an `author` field

The fix correctly skips these expression objects, allowing only simple field name strings to be used for FK ordering, which can be properly resolved in the context of the referencing model.
