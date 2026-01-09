# Fix for translate_url() with Optional Named Groups

## Problem Description

The `translate_url()` function in `django/urls/base.py` creates incorrect URLs when optional named groups are missing in the URL pattern.

### Root Cause

When a URL pattern contains optional named groups (e.g., `r'^optional/(?P<arg1>\d+)/(?:(?P<arg2>\d+)/)?$'`), Python's regex `groupdict()` returns `None` for unmatched optional groups:

```python
# For pattern: r'^optional/(?P<arg1>\d+)/(?:(?P<arg2>\d+)/)?$'
# Matching URL: 'optional/1/'
match.groupdict()  # Returns: {'arg1': '1', 'arg2': None}
```

The problem occurs when `translate_url()` passes these kwargs with `None` values to `reverse()`:

```python
url = reverse(to_be_reversed, args=match.args, kwargs=match.kwargs)
```

The `reverse()` function converts `None` to the string `"None"`, resulting in incorrect URLs like:
- `/optional/1/None/` (INCORRECT) instead of `/optional/1/` (CORRECT)

## Solution

Filter out kwargs with `None` values before passing them to `reverse()`:

```python
# Filter out optional named groups that were not matched (value is None)
# to avoid incorrect URL generation.
kwargs = {k: v for k, v in match.kwargs.items() if v is not None}
url = reverse(to_be_reversed, args=match.args, kwargs=kwargs)
```

## Files Modified

1. **django/urls/base.py** - Added filtering of None values in `translate_url()` function
2. **tests/i18n/patterns/urls/default.py** - Added URL pattern with optional named group for testing
3. **tests/i18n/patterns/locale/nl/LC_MESSAGES/django.po** - Added translation for the test URL pattern
4. **tests/i18n/patterns/tests.py** - Added `test_translate_url_with_optional_named_groups()` test case

## Test Case

The new test case `test_translate_url_with_optional_named_groups()` verifies:

1. URLs with only required parameters (optional parameters missing) translate correctly
2. The translated URL does not contain the string "None"
3. The URL is properly translated to the target language
4. Reverse translation works correctly

## Verification

Run the verification script to see the fix in action:

```bash
python verify_fix.py
```

This demonstrates:
- How `groupdict()` returns `None` for unmatched optional groups
- How the fix filters out `None` values
- The difference between broken and fixed behavior

## Backward Compatibility

This fix is backward compatible because:

1. It only filters out `None` values, which should never be valid URL parameters
2. URLs with all parameters present work exactly as before
3. The fix prevents incorrect URL generation without changing any APIs
4. Existing tests continue to pass

## Edge Cases Handled

- Optional named groups at the end of URL patterns
- Optional named groups in the middle of URL patterns
- Multiple optional named groups
- Mix of required and optional named groups
- Nested optional groups
