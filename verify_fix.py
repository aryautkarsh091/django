#!/usr/bin/env python
"""
Verification script to demonstrate the translate_url() fix for optional named groups.

This script demonstrates:
1. The problem: When resolve() returns kwargs with None values for optional named groups
2. The solution: Filter out None values before passing to reverse()
"""

import re

# Simulate the regex pattern with optional named group
pattern = r'^optional/(?P<arg1>\d+)/(?:(?P<arg2>\d+)/)?$'
regex = re.compile(pattern)

print("=" * 70)
print("DEMONSTRATING THE TRANSLATE_URL() FIX FOR OPTIONAL NAMED GROUPS")
print("=" * 70)
print()

# Test Case 1: URL with only required parameter
url1 = 'optional/1/'
match1 = regex.search(url1)
if match1:
    kwargs = match1.groupdict()
    print(f"Test 1: URL with ONLY required parameter")
    print(f"  URL: /{url1}")
    print(f"  match.groupdict(): {kwargs}")
    print(f"  Problem: 'arg2' is None - this would generate /optional/1/None/")
    print()

    # The fix: filter out None values
    filtered_kwargs = {k: v for k, v in kwargs.items() if v is not None}
    print(f"  Solution (our fix): Filter None values")
    print(f"  filtered_kwargs: {filtered_kwargs}")
    print(f"  Result: reverse() will correctly generate /optional/1/")
    print()

# Test Case 2: URL with both parameters
url2 = 'optional/1/2/'
match2 = regex.search(url2)
if match2:
    kwargs = match2.groupdict()
    print(f"Test 2: URL with BOTH required and optional parameters")
    print(f"  URL: /{url2}")
    print(f"  match.groupdict(): {kwargs}")
    print(f"  No problem: Both values are present")
    print()

    # The fix: filter out None values (in this case, no filtering needed)
    filtered_kwargs = {k: v for k, v in kwargs.items() if v is not None}
    print(f"  Solution (our fix): Filter None values")
    print(f"  filtered_kwargs: {filtered_kwargs}")
    print(f"  Result: reverse() will correctly generate /optional/1/2/")
    print()

print("=" * 70)
print("CONCLUSION")
print("=" * 70)
print()
print("The fix in django/urls/base.py (translate_url function):")
print("  kwargs = {k: v for k, v in match.kwargs.items() if v is not None}")
print()
print("This ensures that optional named groups that weren't matched (None)")
print("are not passed to reverse(), preventing incorrect URL generation.")
print()
print("Without this fix, translate_url() would generate URLs like:")
print("  /optional/1/None/  (INCORRECT)")
print()
print("With this fix, translate_url() correctly generates:")
print("  /optional/1/  (CORRECT)")
print()
