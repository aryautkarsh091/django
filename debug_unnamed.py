#!/usr/bin/env python
"""Debug the replace_unnamed_groups function"""

import re

unnamed_group_matcher = re.compile(r'\(')

def replace_unnamed_groups_debug(pattern):
    r"""
    Find unnamed groups in `pattern` and replace them with '<var>'. E.g.,
    1. ^(?P<a>\w+)/b/(\w+)$ ==> ^(?P<a>\w+)/b/<var>$
    2. ^(?P<a>\w+)/b/((x|y)\w+)$ ==> ^(?P<a>\w+)/b/<var>$
    """
    unnamed_group_indices = [m.start(0) for m in unnamed_group_matcher.finditer(pattern)]
    print(f"Pattern: {pattern}")
    print(f"All '(' matches: {unnamed_group_indices}")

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

    print(f"Group indices (start, end): {group_indices}")
    for start, end in group_indices:
        print(f"  {start}:{end} -> '{pattern[start:end]}'")

    # Remove unnamed group matches inside other unnamed capture groups.
    group_start_end_indices = []
    prev_end = None
    for start, end in group_indices:
        if prev_end and start > prev_end or not prev_end:
            group_start_end_indices.append((start, end))
        prev_end = end

    print(f"Filtered group indices: {group_start_end_indices}")

    if group_start_end_indices:
        # Replace unnamed groups with <var>. Handle the fact that replacing the
        # string between indices will change string length and thus indices
        # will point to the wrong substring if not corrected.
        final_pattern, prev_end = [], None
        for start, end in group_start_end_indices:
            print(f"  Processing group at {start}:{end}")
            if prev_end:
                part = pattern[prev_end:start]
                print(f"    Appending between groups: pattern[{prev_end}:{start}] = '{part}'")
                final_pattern.append(part)
            else:
                part = pattern[:start]
                print(f"    Appending before first group: pattern[:{start}] = '{part}'")
                final_pattern.append(part)
            print(f"    Appending: '<var>'")
            final_pattern.append('<var>')
            prev_end = end
        part = pattern[prev_end:]
        print(f"  Appending remainder: pattern[{prev_end}:] = '{part}'")
        final_pattern.append(part)
        print(f"Final pattern parts: {final_pattern}")
        result = ''.join(final_pattern)
        print(f"Result: {result}")
        return result
    else:
        return pattern

# Test
print("Test 1:")
pattern = r'a/(\w+)/b/(\w+)'
result = replace_unnamed_groups_debug(pattern)
print(f"Expected: a/<var>/b/<var>")
print(f"Got:      {result}")
print()

print("Test 2:")
pattern = r'^(?P<a>\w+)/b/(\w+)$'
result = replace_unnamed_groups_debug(pattern)
print(f"Expected: ^(?P<a>\\w+)/b/<var>$")
print(f"Got:      {result}")
