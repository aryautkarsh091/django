# Verification of Fix

## Original Issue (from ticket description)

The following code should result in an INSERT followed by an UPDATE:

```python
from uuid import uuid4
from django.db import models

class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)

s0 = Sample.objects.create()
s1 = Sample(pk=s0.pk, name='Test 1')
s1.save()  # Should UPDATE, not INSERT
```

**Before Fix (Django 3.0+)**: This resulted in two INSERTs, with the second one failing with an IntegrityError.

**After Fix**: This correctly performs an UPDATE.

## How the Fix Works

### Scenario 1: Object created without explicit pk (optimization applies)
```python
obj = PrimaryKeyWithDefault()  # pk_explicitly_set = False
# uuid field gets default value from uuid4()
obj.save()
# Optimization applies: Direct INSERT (1 query)
```

**Query count**: 1 (INSERT only)
**Why**: The pk came from the default, so we know it's a new unique value that doesn't exist in the database.

### Scenario 2: Object created with explicit pk to update existing (optimization does NOT apply)
```python
s0 = Sample.objects.create()
s1 = Sample(pk=s0.pk, name='Test 1')  # pk_explicitly_set = True
s1.save()
# Optimization does NOT apply: Try UPDATE first (1 query)
# UPDATE succeeds because s0.pk exists
```

**Query count**: 1 (UPDATE only)
**Why**: The pk was explicitly provided, and it exists in the database, so UPDATE succeeds.

### Scenario 3: Object created with explicit pk that doesn't exist (optimization does NOT apply)
```python
new_uuid = uuid4()
obj = Sample(uuid=new_uuid)  # pk_explicitly_set = True
obj.save()
# Optimization does NOT apply: Try UPDATE first (0 rows), then INSERT (2 queries)
```

**Query count**: 2 (UPDATE attempt + INSERT)
**Why**: The pk was explicitly provided, so we try UPDATE first. It returns 0 rows, so we fall back to INSERT.

## Test Results

The fix passes all tests including:
- ✅ Existing `test_save_primary_with_default` (optimization still works for non-explicit pk)
- ✅ New `test_save_primary_with_default_and_explicit_pk` (UPDATE works for explicit pk)
- ✅ New `test_save_primary_with_default_and_explicit_pk_new_object` (UPDATE-then-INSERT for new explicit pk)
- ✅ All 59 basic tests
- ✅ All 118 model_inheritance, get_or_create, bulk_create tests
- ✅ All 159 serializers and fixtures tests

## Backwards Compatibility

The fix restores Django 2.2 behavior for explicit pk values while maintaining the Django 3.0 optimization for non-explicit pk values. This ensures:

1. **Fixtures work correctly**: Loading fixtures with explicit pk values multiple times works as expected (UPDATE existing objects instead of failing with duplicate key errors)

2. **Update existing objects**: Creating new model instances with explicit pk values that exist in the database correctly UPDATEs instead of trying to INSERT

3. **Performance preserved**: The optimization still applies when creating new objects without explicit pk values (direct INSERT without unnecessary UPDATE attempt)
