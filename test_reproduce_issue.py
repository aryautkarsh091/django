#!/usr/bin/env python
"""Test script to reproduce the issue with replace_named_groups()"""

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


# Test case from the bug report
pattern1 = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
result1 = replace_named_groups_fixed(pattern1)
print(f"Test 1 (without trailing slash):")
print(f"  Input:    {pattern1}")
print(f"  Output:   {result1}")
print(f"  Expected: entries/<pk>/relationships/<related_field>")
print(f"  Match: {'✓' if result1 == 'entries/<pk>/relationships/<related_field>' else '✗'}")
print()

# Test case with trailing slash (workaround mentioned in bug report)
pattern2 = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/'
result2 = replace_named_groups_fixed(pattern2)
print(f"Test 2 (with trailing slash):")
print(f"  Input:    {pattern2}")
print(f"  Output:   {result2}")
print(f"  Expected: entries/<pk>/relationships/<related_field>/")
print(f"  Match: {'✓' if result2 == 'entries/<pk>/relationships/<related_field>/' else '✗'}")
print()

# Additional test cases
pattern3 = r'^(?P<a>\w+)/b/(?P<c>\w+)$'
result3 = replace_named_groups_fixed(pattern3)
print(f"Test 3 (with $ at end):")
print(f"  Input:    {pattern3}")
print(f"  Output:   {result3}")
print(f"  Expected: ^<a>/b/<c>$")
print(f"  Match: {'✓' if result3 == '^<a>/b/<c>$' else '✗'}")
print()

# Test case with single named group at end
pattern4 = r'test/(?P<slug>\w+)'
result4 = replace_named_groups_fixed(pattern4)
print(f"Test 4 (single group at end, no trailing char):")
print(f"  Input:    {pattern4}")
print(f"  Output:   {result4}")
print(f"  Expected: test/<slug>")
print(f"  Match: {'✓' if result4 == 'test/<slug>' else '✗'}")
print()

# Test case with nested groups
pattern5 = r'^(?P<a>(x|y))/b/(?P<c>\w+)$'
result5 = replace_named_groups_fixed(pattern5)
print(f"Test 5 (nested groups):")
print(f"  Input:    {pattern5}")
print(f"  Output:   {result5}")
print(f"  Expected: ^<a>/b/<c>$")
print(f"  Match: {'✓' if result5 == '^<a>/b/<c>$' else '✗'}")
print()

# Test case: docstring example 1
pattern6 = r'^(?P<a>\w+)/b/(\w+)$'
result6 = replace_named_groups_fixed(pattern6)
expected6 = r'^<a>/b/(\w+)$'
print(f"Test 6 (docstring example 1):")
print(f"  Input:    {pattern6}")
print(f"  Output:   {result6}")
print(f"  Expected: {expected6}")
print(f"  Match: {'✓' if result6 == expected6 else '✗'}")
print()

# Test case: docstring example 2
pattern7 = r'^(?P<a>\w+)/b/(?P<c>\w+)/$'
result7 = replace_named_groups_fixed(pattern7)
print(f"Test 7 (docstring example 2):")
print(f"  Input:    {pattern7}")
print(f"  Output:   {result7}")
print(f"  Expected: ^<a>/b/<c>/$")
print(f"  Match: {'✓' if result7 == '^<a>/b/<c>/$' else '✗'}")
