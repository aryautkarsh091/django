"""Standalone test to reproduce keyword-only argument issue."""
import sys
sys.path.insert(0, '/app/.stitch-workspace/django')

from django.template import Library, Engine, Context

# Create a test library
register = Library()

@register.simple_tag
def hello(*, greeting='hello'):
    return f'{greeting} world'

@register.simple_tag
def hi(*, greeting):
    return f'{greeting} world'

# Test the library
engine = Engine()
engine.template_libraries['test'] = register

print("Test 1: keyword-only arg with default - providing the kwarg")
try:
    t = engine.from_string("{% load test %}{% hello greeting='hi' %}")
    result = t.render(Context({}))
    print(f"✓ Success: {result.strip()}")
except Exception as e:
    print(f"✗ Failed: {e}")

print("\nTest 2: keyword-only arg with default - using default")
try:
    t = engine.from_string("{% load test %}{% hello %}")
    result = t.render(Context({}))
    print(f"✓ Success: {result.strip()}")
except Exception as e:
    print(f"✗ Failed: {e}")

print("\nTest 3: Duplicate keyword argument - should say 'multiple values'")
try:
    t = engine.from_string("{% load test %}{% hi greeting='hi' greeting='hello' %}")
    result = t.render(Context({}))
    print(f"✗ Should have failed but got: {result}")
except Exception as e:
    expected_msg = "received multiple values for keyword argument"
    if expected_msg in str(e):
        print(f"✓ Correct error: {e}")
    else:
        print(f"✗ Wrong error message: {e}")
