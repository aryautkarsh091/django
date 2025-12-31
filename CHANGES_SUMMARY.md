# Fix: ModelBackend.authenticate() shouldn't make a database query when username is None

## Problem
Previously, `ModelBackend.authenticate()` would make a useless database query when `username` is `None`. This typically happens when credentials are provided for another authentication backend in a multi-backend setup.

The query would be:
```sql
SELECT ... FROM "auth_user" WHERE "auth_user"."username" IS NULL
```

This query doesn't make sense because:
1. `username` is a non-nullable field, so this query will never return results
2. It adds unnecessary overhead when using multiple authentication backends
3. The password hasher is unnecessarily run (which is expensive)

## Solution
Added an early return in `ModelBackend.authenticate()` when `username is None or password is None`:

```python
def authenticate(self, request, username=None, password=None, **kwargs):
    if username is None:
        username = kwargs.get(UserModel.USERNAME_FIELD)
    if username is None or password is None:
        return
    # ... rest of the method
```

## Rationale
1. **No timing attack concerns**: The timing attack prevention in authenticate() is designed to mask timing differences between existing and non-existing users within the same backend. Different backends run different code and will have timing differences anyway.

2. **Performance improvement**: Applications using multiple authentication backends will see reduced database queries and avoid expensive password hashing operations when credentials are None.

3. **Consistent with other backends**: The `RemoteUserBackend` already uses a similar pattern: `if not remote_user: return`

## Changes Made

### Core Changes
- **File**: `django/contrib/auth/backends.py`
  - Added early return in `ModelBackend.authenticate()` when `username is None or password is None`

### Test Coverage
- **File**: `tests/auth_tests/test_none_credentials.py` (new)
  - `ModelBackendNoneCredentialsTest`: Tests for None username/password scenarios
  - `MultipleBackendsTest`: Tests for multi-backend scenarios with custom token backend

- **File**: `tests/auth_tests/test_none_credentials_timing.py` (new)
  - `TimingAttackPreventionTest`: Verifies timing attack prevention is not compromised

## Test Results
All tests pass:
- ✓ 66 auth backend and credentials tests
- ✓ 519 complete auth_tests suite
- ✓ Existing ModelBackend tests unchanged
- ✓ Timing attack prevention still works correctly

## Backward Compatibility
This change is fully backward compatible. The only difference is:
- **Before**: `authenticate(username=None, password='x')` would make 1 useless DB query
- **After**: `authenticate(username=None, password='x')` makes 0 queries

Both return `None`, but the new behavior is more efficient.

## Use Case Example
When using multiple backends like ModelBackend and a custom TokenBackend:

```python
# Before fix:
authenticate(token='abc123')  # Made 2 queries (1 from ModelBackend, 1 from TokenBackend)

# After fix:
authenticate(token='abc123')  # Makes 1 query (only from TokenBackend)
# ModelBackend exits early since username is None
```
