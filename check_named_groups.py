#!/usr/bin/env python
import re

pattern = r'^(?P<a>\w+)/b/(\w+)$'

# Check what's at position 1
print(f"Pattern: {pattern}")
print(f"Character at position 1: '{pattern[1]}'")
print(f"Substring from position 1: '{pattern[1:15]}'")

# Is it a named group?
if pattern[1:4] == '?P<':
    print("This is a named group!")

# We need to check if the '(' starts a named group
def is_named_group_start(pattern, pos):
    """Check if the '(' at position pos starts a named group"""
    if pos + 3 < len(pattern) and pattern[pos:pos+3] == '(?P':
        return True
    return False

# Test
unnamed_group_matcher = re.compile(r'\(')
all_parens = [m.start(0) for m in unnamed_group_matcher.finditer(pattern)]
print(f"\nAll '(' positions: {all_parens}")

for pos in all_parens:
    if is_named_group_start(pattern, pos):
        print(f"  Position {pos}: NAMED group")
    else:
        print(f"  Position {pos}: UNNAMED group")
