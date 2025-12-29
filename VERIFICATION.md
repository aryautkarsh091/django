# Verification of Fix for models.E015 with isnull lookup

## Issue
`models.E015` was incorrectly raised when using valid lookups like `isnull` in the `ordering` Meta option.

## Fix
Modified `django/db/models/base.py` line 1750 to check for both transforms AND lookups:

**Before:**
```python
if fld is None or fld.get_transform(part) is None:
```

**After:**
```python
if fld is None or (fld.get_transform(part) is None and fld.get_lookup(part) is None):
```

## Testing
All tests pass:
- ✓ 216 tests in `invalid_models_tests` (added 4 new tests)
- ✓ 26 tests in `ordering`
- ✓ 150 tests in `check_framework`
- ✓ Total: 392 tests pass

## Example Usage
```python
class Product(models.Model):
    parent = models.ForeignKey('self', models.CASCADE, null=True)

class Supply(models.Model):
    product = models.ForeignKey(Product, models.CASCADE)

class Stock(models.Model):
    supply = models.ForeignKey(Supply, models.CASCADE)

    class Meta:
        ordering = ['supply__product__parent__isnull']  # Now works!
```

Previously, `./manage.py check` would raise `models.E015` error.
Now it passes correctly.
