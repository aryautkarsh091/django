import re

# Copy the function from utils.py
named_group_matcher = re.compile(r'\(\?P(<\w+>)')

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
            # If brackets are balanced, the end of the string for the current
            # named capture group pattern has been reached.
            if unmatched_open_brackets == 0:
                group_pattern_and_name.append((pattern[start:end + idx], group_name))
                break

            # Check for unescaped `(` and `)`. They mark the start and end of a
            # nested group.
            if val == '(' and prev_char != '\\':
                unmatched_open_brackets += 1
            elif val == ')' and prev_char != '\\':
                unmatched_open_brackets -= 1
            prev_char = val

    # Replace the string for named capture groups with their group names.
    for group_pattern, group_name in group_pattern_and_name:
        pattern = pattern.replace(group_pattern, group_name)
    return pattern


# Test case from the issue
print("=" * 60)
print("Test 1: Pattern WITHOUT trailing slash (BUG)")
print("=" * 60)
pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
result = replace_named_groups(pattern)
print('Input:', pattern)
print('Output:', result)
print('Expected: entries/<pk>/relationships/<related_field>')
print('ISSUE:', '(?P<related_field>' in result, '- The named group is NOT replaced!')
print()

# Test with trailing slash (workaround)
print("=" * 60)
print("Test 2: Pattern WITH trailing slash (WORKS)")
print("=" * 60)
pattern_with_slash = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/'
result_with_slash = replace_named_groups(pattern_with_slash)
print('Input with slash:', pattern_with_slash)
print('Output:', result_with_slash)
print('Expected: entries/<pk>/relationships/<related_field>/')
print('WORKS:', '<related_field>' in result_with_slash)
print()

# Debug: Let's trace what's happening
print("=" * 60)
print("Debug: Tracing the bug")
print("=" * 60)
pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
named_group_indices = [
    (m.start(0), m.end(0), m.group(1))
    for m in named_group_matcher.finditer(pattern)
]
print(f"Named group indices found: {named_group_indices}")

group_pattern_and_name = []
for start, end, group_name in named_group_indices:
    print(f"\nProcessing group: {group_name}")
    print(f"  Start: {start}, End: {end}")
    print(f"  Looking at substring from position {end}: '{pattern[end:]}'")

    unmatched_open_brackets, prev_char = 1, None
    for idx, val in enumerate(pattern[end:]):
        if unmatched_open_brackets == 0:
            extracted_pattern = pattern[start:end + idx]
            print(f"  Brackets balanced at idx={idx}, extracted: '{extracted_pattern}'")
            group_pattern_and_name.append((extracted_pattern, group_name))
            break

        if val == '(' and prev_char != '\\':
            unmatched_open_brackets += 1
        elif val == ')' and prev_char != '\\':
            unmatched_open_brackets -= 1
            print(f"  At idx={idx}, char='{val}', brackets={unmatched_open_brackets}")
        prev_char = val
    else:
        # This else block executes if the for loop completes without breaking
        print(f"  WARNING: Loop completed without finding closing bracket!")
        print(f"  Final bracket count: {unmatched_open_brackets}")

print(f"\nGroup patterns found: {group_pattern_and_name}")
