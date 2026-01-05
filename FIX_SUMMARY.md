# Fix for Keyword-Only Arguments with Defaults in Template Tags

## Problem

Custom template tags (both `simple_tag` and `inclusion_tag`) raised incorrect `TemplateSyntaxError` when using keyword-only arguments with default values.

### Issue 1: Keyword-only arguments with defaults rejected valid keyword arguments
```python
@register.simple_tag
def hello(*, greeting='hello'):
    return f'{greeting} world'
```

```django
{% hello greeting='hi' %}
```

**Before fix**: `TemplateSyntaxError: 'hello' received unexpected keyword argument 'greeting'`
**After fix**: Works correctly, returns `'hi world'`

### Issue 2: Wrong error message for duplicate keyword arguments
```python
@register.simple_tag
def hi(*, greeting):
    return f'{greeting} world'
```

```django
{% hi greeting='hi' greeting='hello' %}
```

**Before fix**: `TemplateSyntaxError: 'hi' received unexpected keyword argument 'greeting'`
**After fix**: `TemplateSyntaxError: 'hi' received multiple values for keyword argument 'greeting'`

## Root Cause

The `parse_bits()` function in `django/template/library.py` had two issues:

1. **Order of checks**: It checked for unexpected keyword arguments before checking for duplicates
2. **Incomplete validation**: It only checked if a keyword argument was in `unhandled_kwargs` (keyword-only args WITHOUT defaults), not all keyword-only arguments in `kwonly`

## Solution

Modified the `parse_bits()` function in `django/template/library.py` (lines 258-283):

### Changes Made:

1. **Moved duplicate check first** (line 264-268): Check if the keyword argument has already been supplied before checking if it's valid. This ensures the correct error message for duplicates.

2. **Fixed validation logic** (line 269): Changed from checking `param not in unhandled_kwargs` to checking `param not in kwonly`. This allows all keyword-only arguments (both with and without defaults) to be accepted.

### Code Changes:

```python
# Before:
if param not in params and param not in unhandled_kwargs and varkw is None:
    raise TemplateSyntaxError(...)
elif param in kwargs:
    raise TemplateSyntaxError(...)

# After:
if param in kwargs:
    raise TemplateSyntaxError(...)  # Check duplicates first
elif param not in params and param not in kwonly and varkw is None:
    raise TemplateSyntaxError(...)  # Check against all kwonly args
```

## Files Modified

### 1. `django/template/library.py`
- Fixed `parse_bits()` function to properly handle keyword-only arguments with defaults

### 2. `tests/template_tests/templatetags/custom.py`
- Added `hello()` tag: keyword-only arg with default
- Added `hi()` tag: keyword-only arg without default

### 3. `tests/template_tests/templatetags/inclusion.py`
- Added `inclusion_hello()` tag: keyword-only arg with default
- Added `inclusion_hi()` tag: keyword-only arg without default

### 4. `tests/template_tests/test_custom.py`
- Added test cases for keyword-only arguments with defaults
- Added test case for duplicate keyword argument error message

## Testing

All existing tests pass plus new test cases:

```bash
./runtests.py template_tests.test_custom --verbosity=2
# Result: 22 tests passed

./runtests.py template_tests --verbosity=1
# Result: 1387 tests passed (skipped=1)
```

### New Test Coverage:

**Simple Tags:**
- `{% hello greeting="hi" %}` - Override default value
- `{% hello %}` - Use default value
- `{% hi greeting="hi" greeting="hello" %}` - Duplicate kwarg error

**Inclusion Tags:**
- `{% inclusion_hello greeting="hi" %}` - Override default value
- `{% inclusion_hello %}` - Use default value
- `{% inclusion_hi greeting="hi" greeting="hello" %}` - Duplicate kwarg error

## Impact

This fix affects all custom template tags that use:
- `@register.simple_tag` with keyword-only arguments with defaults
- `@register.inclusion_tag` with keyword-only arguments with defaults

The fix is backward compatible - all existing code continues to work, and new patterns are now supported.

## Version Info

This issue has existed since Django 2.0 when the `parse_bits()` function was introduced.
