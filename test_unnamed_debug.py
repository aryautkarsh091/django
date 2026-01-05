import re

unnamed_group_matcher = re.compile(r'\(')

# Test pattern
pattern = r'^(?P<a>\w+)/b/(\w+)$'

matches = list(unnamed_group_matcher.finditer(pattern))
print(f"Pattern: {pattern}")
print(f"All '(' matches: {[(m.start(0), pattern[m.start(0):m.start(0)+10]) for m in matches]}")

# Position 2 is (?P<a>...) - should not be matched as unnamed
# Position 14 is (\w+) - should be matched as unnamed
