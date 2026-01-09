#!/usr/bin/env python
"""Test both replace_named_groups and replace_unnamed_groups"""

import re

# Copy the functions from utils.py
named_group_matcher = re.compile(r'\(\?P(<\w+>)')
unnamed_group_matcher = re.compile(r'\(')

def replace_named_groups(pattern):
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


def replace_unnamed_groups(pattern):
    r"""
    Find unnamed groups in `pattern` and replace them with '<var>'. E.g.,
    1. ^(?P<a>\w+)/b/(\w+)$ ==> ^(?P<a>\w+)/b/<var>$
    2. ^(?P<a>\w+)/b/((x|y)\w+)$ ==> ^(?P<a>\w+)/b/<var>$
    """
    # Exclude named groups, groups that start with '(?P<'.
    unnamed_group_indices = [
        m.start(0) for m in unnamed_group_matcher.finditer(pattern)
        if pattern[m.start(0):m.start(0) + 3] != '(?P'
    ]
    # Indices of the start of unnamed capture groups.
    group_indices = []
    # Loop over the start indices of the groups.
    for start in unnamed_group_indices:
        # Handle nested parentheses, e.g. '^b/((x|y)\w+)$'.
        unmatched_open_brackets, prev_char = 1, None
        for idx, val in enumerate(pattern[start + 1:]):
            # Check for unescaped `(` and `)`. They mark the start and end of
            # a nested group.
            if val == '(' and prev_char != '\\':
                unmatched_open_brackets += 1
            elif val == ')' and prev_char != '\\':
                unmatched_open_brackets -= 1
            prev_char = val

            if unmatched_open_brackets == 0:
                group_indices.append((start, start + 1 + idx + 1))
                break

    # Remove unnamed group matches inside other unnamed capture groups.
    group_start_end_indices = []
    prev_end = None
    for start, end in group_indices:
        if prev_end and start > prev_end or not prev_end:
            group_start_end_indices.append((start, end))
        prev_end = end

    if group_start_end_indices:
        # Replace unnamed groups with <var>. Handle the fact that replacing the
        # string between indices will change string length and thus indices
        # will point to the wrong substring if not corrected.
        final_pattern, prev_end = [], None
        for start, end in group_start_end_indices:
            if prev_end:
                final_pattern.append(pattern[prev_end:start])
            else:
                final_pattern.append(pattern[:start])
            final_pattern.append('<var>')
            prev_end = end
        final_pattern.append(pattern[prev_end:])
        return ''.join(final_pattern)
    else:
        return pattern


def simplify_regex(pattern):
    r"""
    Clean up urlpattern regexes into something more readable by humans. For
    example, turn "^(?P<sport_slug>\w+)/athletes/(?P<athlete_slug>\w+)/$"
    into "/<sport_slug>/athletes/<athlete_slug>/".
    """
    pattern = replace_named_groups(pattern)
    pattern = replace_unnamed_groups(pattern)
    # clean up any outstanding regex-y characters.
    pattern = pattern.replace('^', '').replace('$', '').replace('?', '')
    if not pattern.startswith('/'):
        pattern = '/' + pattern
    return pattern


# Test replace_named_groups
print("=" * 60)
print("Testing replace_named_groups")
print("=" * 60)

test_cases_named = [
    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
     'entries/<pk>/relationships/<related_field>'),
    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/',
     'entries/<pk>/relationships/<related_field>/'),
    (r'^(?P<a>\w+)/b/(?P<c>\w+)$',
     '^<a>/b/<c>$'),
    (r'test/(?P<slug>\w+)',
     'test/<slug>'),
    (r'^(?P<a>(x|y))/b/(?P<c>\w+)$',
     '^<a>/b/<c>$'),
    (r'^(?P<a>\w+)/b/(\w+)$',
     r'^<a>/b/(\w+)$'),
]

for pattern, expected in test_cases_named:
    result = replace_named_groups(pattern)
    status = '✓' if result == expected else '✗'
    print(f"{status} {pattern}")
    if result != expected:
        print(f"  Expected: {expected}")
        print(f"  Got:      {result}")

print()

# Test replace_unnamed_groups
print("=" * 60)
print("Testing replace_unnamed_groups")
print("=" * 60)

test_cases_unnamed = [
    (r'^(?P<a>\w+)/b/(\w+)$',
     r'^(?P<a>\w+)/b/<var>$'),
    (r'^(?P<a>\w+)/b/((x|y)\w+)$',
     r'^(?P<a>\w+)/b/<var>$'),
    (r'test/(\w+)',
     r'test/<var>'),
    (r'test/(\w+)$',
     r'test/<var>$'),
    (r'a/(\w+)/b/(\w+)',
     r'a/<var>/b/<var>'),
]

for pattern, expected in test_cases_unnamed:
    result = replace_unnamed_groups(pattern)
    status = '✓' if result == expected else '✗'
    print(f"{status} {pattern}")
    if result != expected:
        print(f"  Expected: {expected}")
        print(f"  Got:      {result}")

print()

# Test simplify_regex (the main use case)
print("=" * 60)
print("Testing simplify_regex (complete workflow)")
print("=" * 60)

test_cases_simplify = [
    (r'^(?P<sport_slug>\w+)/athletes/(?P<athlete_slug>\w+)/$',
     '/<sport_slug>/athletes/<athlete_slug>/'),
    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
     '/entries/<pk>/relationships/<related_field>'),
    (r'^test/(?P<id>\d+)$',
     '/test/<id>'),
    (r'^api/(?P<version>\w+)/users/(?P<user_id>\d+)$',
     '/api/<version>/users/<user_id>'),
]

for pattern, expected in test_cases_simplify:
    result = simplify_regex(pattern)
    status = '✓' if result == expected else '✗'
    print(f"{status} {pattern}")
    if result != expected:
        print(f"  Expected: {expected}")
        print(f"  Got:      {result}")
