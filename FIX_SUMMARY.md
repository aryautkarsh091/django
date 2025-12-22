# Fix for Template Tag Keyword-Only Arguments with Defaults

## Problem Description

Custom template tags created with `@register.simple_tag` or `@register.inclusion_tag` that use keyword-only arguments with default values were incorrectly raising `TemplateSyntaxError` when those keyword arguments were provided.

### Example of the Bug

```python
@register.simple_tag
def hello(*, greeting='hello'):
    return f'{greeting} world'
```

When calling this tag with:
```django
{% hello greeting='hi' %}
```

It would incorrectly raise:
```
'hello' received unexpected keyword argument 'greeting'
```

Additionally, when providing a duplicate keyword-only argument, the error message was incorrect:
```django
{% hi greeting='hi' greeting='hello' %}
```

Would raise:
```
'hi' received unexpected keyword argument 'greeting'
```

Instead of the more accurate:
```
'hi' received multiple values for keyword argument 'greeting'
```

## Root Cause

The issue was in the `parse_bits()` function in `django/template/library.py`. The function validates keyword arguments by checking if they exist in:
1. `params` - regular positional parameters
2. `unhandled_kwargs` - keyword-only parameters WITHOUT defaults
3. `varkw` - **kwargs if present

The problem was that keyword-only parameters WITH defaults were not included in `unhandled_kwargs` (they are excluded by lines 254-257), but they are valid parameters that should be accepted. They exist in the `kwonly` list but were not being checked.

Additionally, the order of validation checks was incorrect - it was checking for "unexpected keyword argument" before checking for "multiple values for keyword argument", leading to the wrong error message in duplicate parameter scenarios.

## Solution

The fix involves two changes to the `parse_bits()` function (lines 258-283 in `django/template/library.py`):

1. **Reorder the validation checks**: Check for duplicate parameters first, before checking for unexpected parameters
2. **Include all keyword-only parameters in validation**: Change the validation condition from:
   ```python
   if param not in params and param not in unhandled_kwargs and varkw is None:
   ```
   to:
   ```python
   if param not in params and param not in kwonly and varkw is None:
   ```

This ensures that ALL keyword-only parameters (both with and without defaults) are accepted as valid keyword arguments.

## Code Changes

### File: `django/template/library.py`

**Before:**
```python
kwarg = token_kwargs([bit], parser)
if kwarg:
    param, value = kwarg.popitem()
    if param not in params and param not in unhandled_kwargs and varkw is None:
        # An unexpected keyword argument was supplied
        raise TemplateSyntaxError(...)
    elif param in kwargs:
        # The keyword argument has already been supplied once
        raise TemplateSyntaxError(...)
```

**After:**
```python
kwarg = token_kwargs([bit], parser)
if kwarg:
    param, value = kwarg.popitem()
    if param in kwargs:
        # The keyword argument has already been supplied once
        raise TemplateSyntaxError(
            "'%s' received multiple values for keyword argument '%s'" %
            (name, param))
    elif param not in params and param not in kwonly and varkw is None:
        # An unexpected keyword argument was supplied
        raise TemplateSyntaxError(
            "'%s' received unexpected keyword argument '%s'" %
            (name, param))
```

## Test Cases Added

### Simple Tags (`tests/template_tests/templatetags/custom.py`)

Added test functions:
- `hello(*, greeting='hello')` - keyword-only arg with default
- `hi(*, greeting)` - keyword-only arg without default (for error testing)

### Inclusion Tags (`tests/template_tests/templatetags/inclusion.py`)

Added test functions:
- `inclusion_keyword_only_default(*, kwarg=42)` - keyword-only arg with default
- `inclusion_hello(*, greeting='hello')` - keyword-only arg with default
- `inclusion_hi(*, greeting)` - keyword-only arg without default

### Test Cases (`tests/template_tests/test_custom.py`)

Added tests verifying:
1. Tags work with keyword-only arguments using defaults
2. Tags work when keyword-only arguments are explicitly provided
3. Correct error messages for duplicate keyword arguments

## Test Results

All tests pass:
- ✅ `template_tests.test_custom.SimpleTagTests` - 8 tests
- ✅ `template_tests.test_custom.InclusionTagTests` - 8 tests
- ✅ `template_tests.test_library` - 20 tests
- ✅ All `template_tests` - 1387 tests (5 skipped)

## Impact

This fix enables template tag authors to use modern Python syntax (keyword-only arguments with defaults) in their custom tags, making the API more flexible and consistent with Python 3's function signature capabilities.

The fix is backward compatible - all existing template tags continue to work as before.
