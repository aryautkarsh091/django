"""Test script to reproduce the keyword-only argument issue."""
from django.template import Engine

# Test case 1: keyword-only arg with default should accept the kwarg
template_code1 = """
{% load custom %}{% simple_keyword_only_default kwarg=99 %}
"""

# Test case 2: Multiple values for same kwarg should give proper error
template_code2 = """
{% load custom %}{% simple_keyword_only_param kwarg='hi' kwarg='hello' %}
"""

LIBRARIES = {
    'custom': 'template_tests.templatetags.custom',
}

engine = Engine(app_dirs=True, libraries=LIBRARIES)

print("Test 1: Using keyword-only arg with default value")
try:
    t = engine.from_string(template_code1)
    result = t.render({})
    print(f"✓ Success: {result.strip()}")
except Exception as e:
    print(f"✗ Failed: {e}")

print("\nTest 2: Duplicate keyword argument should give correct error")
try:
    t = engine.from_string(template_code2)
    result = t.render({})
    print(f"✗ Should have failed but got: {result}")
except Exception as e:
    expected_msg = "received multiple values for keyword argument"
    if expected_msg in str(e):
        print(f"✓ Correct error: {e}")
    else:
        print(f"✗ Wrong error message: {e}")
