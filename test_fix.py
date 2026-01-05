import re

# Copy the function from utils.py
named_group_matcher = re.compile(r'\(\?P(<\w+>)')

def replace_named_groups_fixed(pattern):
    r"""
    Find named groups in `pattern` and replace them with the group name. E.g.,
    1. ^(?P<a>\w+)/b/(\w+)$ ==> ^<a>/b/(\w+)$
    2. ^(?P<a>\w+)/b/(?P<c>\w+)/$ ==> ^<a>/b/<c>/$
    """
    named_group_indices = [
        (m.start(0), m.end(0), m.group(1))
        for m in named_group_matcher.finditer(pattern)
    ]
    # Tuples of (named capture group pattern, group name).
    group_pattern_and_name = []
    # Loop over the groups and their start and end indices.
    for start, end, group_name in named_group_indices:
        # Handle nested parentheses, e.g. '^(?P<a>(x|y))/b'.
        unmatched_open_brackets, prev_char = 1, None
        for idx, val in enumerate(pattern[end:]):
            # Check for unescaped `(` and `)`. They mark the start and end of a
            # nested group.
            if val == '(' and prev_char != '\\':
                unmatched_open_brackets += 1
            elif val == ')' and prev_char != '\\':
                unmatched_open_brackets -= 1
            prev_char = val

            # If brackets are balanced, the end of the string for the current
            # named capture group pattern has been reached.
            if unmatched_open_brackets == 0:
                group_pattern_and_name.append((pattern[start:end + idx + 1], group_name))
                break

    # Replace the string for named capture groups with their group names.
    for group_pattern, group_name in group_pattern_and_name:
        pattern = pattern.replace(group_pattern, group_name)
    return pattern


# Test cases
test_cases = [
    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
     'entries/<pk>/relationships/<related_field>',
     'Trailing group without slash'),

    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/',
     'entries/<pk>/relationships/<related_field>/',
     'Trailing group with slash'),

    (r'^(?P<a>\w+)/b/(\w+)$',
     '^<a>/b/(\w+)$',
     'Named group at start'),

    (r'^(?P<a>\w+)/b/(?P<c>\w+)/$',
     '^<a>/b/<c>/$',
     'Multiple named groups'),

    (r'^(?P<a>(x|y))/b',
     '^<a>/b',
     'Nested parentheses'),

    (r'(?P<single>\w+)',
     '<single>',
     'Single named group, nothing else'),
]

print("Testing the fixed function:")
print("=" * 80)
all_passed = True
for pattern, expected, description in test_cases:
    result = replace_named_groups_fixed(pattern)
    passed = result == expected
    all_passed = all_passed and passed
    status = "✓ PASS" if passed else "✗ FAIL"
    print(f"{status} - {description}")
    print(f"  Input:    {pattern}")
    print(f"  Expected: {expected}")
    print(f"  Got:      {result}")
    print()

if all_passed:
    print("✓ All tests passed!")
else:
    print("✗ Some tests failed!")
