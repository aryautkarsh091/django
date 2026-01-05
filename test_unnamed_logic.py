import re

unnamed_group_matcher = re.compile(r'\(')

def replace_unnamed_groups_original(pattern):
    r"""
    Find unnamed groups in `pattern` and replace them with '<var>'. E.g.,
    1. ^(?P<a>\w+)/b/(\w+)$ ==> ^(?P<a>\w+)/b/<var>$
    2. ^(?P<a>\w+)/b/((x|y)\w+)$ ==> ^(?P<a>\w+)/b/<var>$
    """
    unnamed_group_indices = [m.start(0) for m in unnamed_group_matcher.finditer(pattern)]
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
            final_pattern.append(pattern[:start] + '<var>')
            prev_end = end
        final_pattern.append(pattern[prev_end:])
        return ''.join(final_pattern)
    else:
        return pattern


# Test cases
pattern = r'^(?P<a>\w+)/b/(\w+)$'
print(f"Pattern: {pattern}")
print(f"Result: {replace_unnamed_groups_original(pattern)}")
print(f"Expected: ^(?P<a>\\w+)/b/<var>$")
print()

# Let's trace what happens
unnamed_group_indices = [m.start(0) for m in unnamed_group_matcher.finditer(pattern)]
print(f"All '(' positions: {unnamed_group_indices}")

for start in unnamed_group_indices:
    substring = pattern[start:start+10]
    print(f"  Position {start}: '{substring}'")
    # Check if it's a named group
    if pattern[start:start+3] == '(?P':
        print(f"    -> This is a NAMED group, should be skipped")
    else:
        print(f"    -> This is an UNNAMED group, should be replaced")
