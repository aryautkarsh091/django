"""
Unit test for the checkbox bug fix with SplitArrayField and BooleanField.
This test doesn't require a database connection.
"""
import sys
import os

# Add Django to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import django
from django.conf import settings

# Configure Django settings
settings.configure(
    DEBUG=True,
    SECRET_KEY='test-secret-key',
    INSTALLED_APPS=[
        'django.contrib.postgres',
    ],
    USE_I18N=True,
    USE_L10N=True,
)
django.setup()

from django import forms
from django.contrib.postgres.forms import SplitArrayWidget


def test_checkbox_context_isolation():
    """Test that CheckboxInput modifications don't affect other widgets in SplitArrayWidget."""
    print("Testing checkbox context isolation...")

    widget = SplitArrayWidget(forms.CheckboxInput(), size=5)
    context = widget.get_context('test_field', [True, False, True, False, False])

    subwidgets = context['widget']['subwidgets']
    assert len(subwidgets) == 5, f"Expected 5 subwidgets, got {len(subwidgets)}"

    expected_checked = [True, False, True, False, False]
    actual_checked = [subwidget['attrs'].get('checked', False) for subwidget in subwidgets]

    print(f"  Expected: {expected_checked}")
    print(f"  Actual:   {actual_checked}")

    for i, (expected, actual) in enumerate(zip(expected_checked, actual_checked)):
        assert expected == actual, (
            f"Subwidget {i}: Expected checked={expected}, got checked={actual}"
        )

    print("  ✓ All checkboxes have correct state!")
    return True


def test_text_input_still_works():
    """Ensure the fix doesn't break normal TextInput widgets."""
    print("\nTesting TextInput widgets still work...")

    widget = SplitArrayWidget(forms.TextInput(), size=3)
    context = widget.get_context('test_field', ['a', 'b', 'c'])

    subwidgets = context['widget']['subwidgets']
    assert len(subwidgets) == 3, f"Expected 3 subwidgets, got {len(subwidgets)}"

    expected_values = ['a', 'b', 'c']
    actual_values = [subwidget['value'] for subwidget in subwidgets]

    print(f"  Expected: {expected_values}")
    print(f"  Actual:   {actual_values}")

    for i, (expected, actual) in enumerate(zip(expected_values, actual_values)):
        assert expected == actual, (
            f"Subwidget {i}: Expected value={expected}, got value={actual}"
        )

    print("  ✓ All TextInput widgets render correctly!")
    return True


def test_mixed_checkbox_patterns():
    """Test various checkbox patterns to ensure robustness."""
    print("\nTesting various checkbox patterns...")

    test_patterns = [
        [True, True, True, True, True],
        [False, False, False, False, False],
        [True, False, True, False, True],
        [False, True, False, True, False],
        [True, True, False, False, True],
    ]

    widget = SplitArrayWidget(forms.CheckboxInput(), size=5)

    for pattern in test_patterns:
        context = widget.get_context('test_field', pattern)
        subwidgets = context['widget']['subwidgets']
        actual_checked = [subwidget['attrs'].get('checked', False) for subwidget in subwidgets]

        print(f"  Pattern: {pattern}")
        print(f"  Result:  {actual_checked}")

        assert pattern == actual_checked, (
            f"Pattern mismatch: Expected {pattern}, got {actual_checked}"
        )

    print("  ✓ All patterns work correctly!")
    return True


def test_attrs_not_shared():
    """Test that attrs dict is not shared between widgets."""
    print("\nTesting attrs isolation...")

    widget = SplitArrayWidget(forms.CheckboxInput(), size=3)
    context = widget.get_context('test_field', [True, False, True], {'id': 'test'})

    subwidgets = context['widget']['subwidgets']

    # Verify that each subwidget has its own attrs dict
    attrs_list = [subwidget['attrs'] for subwidget in subwidgets]

    # Check that they are different objects
    for i in range(len(attrs_list)):
        for j in range(i + 1, len(attrs_list)):
            assert attrs_list[i] is not attrs_list[j], (
                f"Subwidget {i} and {j} share the same attrs dict!"
            )

    print("  ✓ Each subwidget has its own attrs dict!")
    return True


if __name__ == '__main__':
    print("=" * 70)
    print("Running unit tests for checkbox bug fix")
    print("=" * 70)

    try:
        test_checkbox_context_isolation()
        test_text_input_still_works()
        test_mixed_checkbox_patterns()
        test_attrs_not_shared()

        print("\n" + "=" * 70)
        print("✓ ALL TESTS PASSED!")
        print("=" * 70)
        sys.exit(0)
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
