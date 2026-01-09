"""
Tests for replace_named_groups and replace_unnamed_groups functions.
"""
from django.contrib.admindocs.utils import replace_named_groups, replace_unnamed_groups
from django.contrib.admindocs.views import simplify_regex
from django.test import SimpleTestCase


class TestReplaceNamedGroups(SimpleTestCase):
    """Tests for replace_named_groups function."""

    def test_single_named_group_at_start(self):
        """Named group at the start should be replaced."""
        pattern = r'(?P<slug>\w+)/test'
        result = replace_named_groups(pattern)
        self.assertEqual(result, '<slug>/test')

    def test_single_named_group_at_end(self):
        """Named group at the end without trailing characters should be replaced."""
        pattern = r'test/(?P<slug>\w+)'
        result = replace_named_groups(pattern)
        self.assertEqual(result, 'test/<slug>')

    def test_single_named_group_at_end_with_dollar(self):
        """Named group at the end with $ anchor should be replaced."""
        pattern = r'test/(?P<slug>\w+)$'
        result = replace_named_groups(pattern)
        self.assertEqual(result, 'test/<slug>$')

    def test_multiple_named_groups(self):
        """Multiple named groups should all be replaced."""
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)$'
        result = replace_named_groups(pattern)
        self.assertEqual(result, '^<a>/b/<c>$')

    def test_named_groups_without_trailing_slash(self):
        """Bug report case: named group at end without trailing slash."""
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
        result = replace_named_groups(pattern)
        self.assertEqual(result, 'entries/<pk>/relationships/<related_field>')

    def test_named_groups_with_trailing_slash(self):
        """Named groups with trailing slash should be replaced."""
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/'
        result = replace_named_groups(pattern)
        self.assertEqual(result, 'entries/<pk>/relationships/<related_field>/')

    def test_named_group_with_nested_unnamed_group(self):
        """Named group containing nested unnamed group."""
        pattern = r'^(?P<a>(x|y))/b/(?P<c>\w+)$'
        result = replace_named_groups(pattern)
        self.assertEqual(result, '^<a>/b/<c>$')

    def test_mixed_named_and_unnamed_groups(self):
        """Named groups should be replaced, unnamed should remain."""
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        result = replace_named_groups(pattern)
        self.assertEqual(result, r'^<a>/b/(\w+)$')

    def test_docstring_example_1(self):
        """Test example from docstring."""
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        result = replace_named_groups(pattern)
        self.assertEqual(result, r'^<a>/b/(\w+)$')

    def test_docstring_example_2(self):
        """Test example from docstring."""
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)/$'
        result = replace_named_groups(pattern)
        self.assertEqual(result, '^<a>/b/<c>/$')


class TestReplaceUnnamedGroups(SimpleTestCase):
    """Tests for replace_unnamed_groups function."""

    def test_single_unnamed_group_at_end(self):
        """Unnamed group at the end should be replaced."""
        pattern = r'test/(\w+)'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, 'test/<var>')

    def test_single_unnamed_group_at_end_with_dollar(self):
        """Unnamed group at the end with $ anchor should be replaced."""
        pattern = r'test/(\w+)$'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, 'test/<var>$')

    def test_multiple_unnamed_groups(self):
        """Multiple unnamed groups should all be replaced."""
        pattern = r'a/(\w+)/b/(\w+)'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, 'a/<var>/b/<var>')

    def test_unnamed_group_with_named_group(self):
        """Named groups should not be replaced."""
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, r'^(?P<a>\w+)/b/<var>$')

    def test_nested_unnamed_groups(self):
        """Nested unnamed groups should be replaced as a single group."""
        pattern = r'^(?P<a>\w+)/b/((x|y)\w+)$'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, r'^(?P<a>\w+)/b/<var>$')

    def test_docstring_example_1(self):
        """Test example from docstring."""
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, r'^(?P<a>\w+)/b/<var>$')

    def test_docstring_example_2(self):
        """Test example from docstring."""
        pattern = r'^(?P<a>\w+)/b/((x|y)\w+)$'
        result = replace_unnamed_groups(pattern)
        self.assertEqual(result, r'^(?P<a>\w+)/b/<var>$')


class TestSimplifyRegex(SimpleTestCase):
    """Tests for simplify_regex function (integration tests)."""

    def test_basic_named_groups(self):
        """Test basic pattern with named groups."""
        pattern = r'^(?P<sport_slug>\w+)/athletes/(?P<athlete_slug>\w+)/$'
        result = simplify_regex(pattern)
        self.assertEqual(result, '/<sport_slug>/athletes/<athlete_slug>/')

    def test_bug_report_case(self):
        """Test the bug report case: named groups without trailing slash."""
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
        result = simplify_regex(pattern)
        self.assertEqual(result, '/entries/<pk>/relationships/<related_field>')

    def test_mixed_groups_with_anchors(self):
        """Test pattern with mixed groups and anchors."""
        pattern = r'^(?P<version>\w+)/users/(?P<user_id>\d+)$'
        result = simplify_regex(pattern)
        self.assertEqual(result, '/<version>/users/<user_id>')

    def test_pattern_without_leading_slash(self):
        """Pattern without leading slash should get one added."""
        pattern = r'test/(?P<id>\d+)$'
        result = simplify_regex(pattern)
        self.assertEqual(result, '/test/<id>')
