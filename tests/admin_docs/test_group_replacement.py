"""
Tests for replace_named_groups() and replace_unnamed_groups() functions.
"""
from django.contrib.admindocs.utils import (
    replace_named_groups, replace_unnamed_groups,
)
from django.contrib.admindocs.views import simplify_regex
from django.test import SimpleTestCase


class ReplaceNamedGroupsTests(SimpleTestCase):
    """
    Tests for the replace_named_groups() function.
    """

    def test_trailing_named_group_without_trailing_slash(self):
        """
        Test that a named group at the end of a pattern without trailing slash
        is properly replaced. This was the original bug reported.
        """
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
        result = replace_named_groups(pattern)
        expected = 'entries/<pk>/relationships/<related_field>'
        self.assertEqual(result, expected)

    def test_trailing_named_group_with_trailing_slash(self):
        """
        Test that a named group before a trailing slash is replaced.
        """
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/'
        result = replace_named_groups(pattern)
        expected = 'entries/<pk>/relationships/<related_field>/'
        self.assertEqual(result, expected)

    def test_single_named_group_at_end(self):
        """
        Test that a single named group at the end of a pattern is replaced.
        """
        pattern = r'test/(?P<id>\d+)'
        result = replace_named_groups(pattern)
        expected = 'test/<id>'
        self.assertEqual(result, expected)

    def test_named_group_before_dollar_sign(self):
        """
        Test that a named group before $ (end anchor) is replaced.
        """
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)$'
        result = replace_named_groups(pattern)
        expected = '^<a>/b/<c>$'
        self.assertEqual(result, expected)

    def test_named_group_before_dollar_with_slash(self):
        """
        Test named groups with trailing slash before $.
        """
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)/$'
        result = replace_named_groups(pattern)
        expected = '^<a>/b/<c>/$'
        self.assertEqual(result, expected)

    def test_nested_groups(self):
        """
        Test that nested parentheses within a named group are handled correctly.
        """
        pattern = r'^(?P<a>(x|y))/b/(?P<c>\w+)$'
        result = replace_named_groups(pattern)
        expected = '^<a>/b/<c>$'
        self.assertEqual(result, expected)

    def test_named_group_with_unnamed_group(self):
        """
        Test that named and unnamed groups can coexist.
        """
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        result = replace_named_groups(pattern)
        expected = '^<a>/b/(\w+)$'
        self.assertEqual(result, expected)

    def test_multiple_named_groups_middle_and_end(self):
        """
        Test multiple named groups with the last one at the end.
        """
        pattern = r'api/(?P<version>\d+)/users/(?P<user_id>\d+)'
        result = replace_named_groups(pattern)
        expected = 'api/<version>/users/<user_id>'
        self.assertEqual(result, expected)

    def test_named_group_with_complex_pattern(self):
        """
        Test named groups with complex regex patterns.
        """
        pattern = r'(?P<year>[0-9]{4})/(?P<month>[0-9]{2})/(?P<slug>[-\w]+)'
        result = replace_named_groups(pattern)
        expected = '<year>/<month>/<slug>'
        self.assertEqual(result, expected)

    def test_empty_pattern(self):
        """
        Test that empty pattern remains empty.
        """
        pattern = r''
        result = replace_named_groups(pattern)
        expected = ''
        self.assertEqual(result, expected)

    def test_pattern_without_named_groups(self):
        """
        Test that patterns without named groups remain unchanged.
        """
        pattern = r'test/(\d+)/detail/'
        result = replace_named_groups(pattern)
        expected = r'test/(\d+)/detail/'
        self.assertEqual(result, expected)


class ReplaceUnnamedGroupsTests(SimpleTestCase):
    """
    Tests for the replace_unnamed_groups() function.
    """

    def test_trailing_unnamed_group(self):
        """
        Test that an unnamed group at the end of a pattern is replaced.
        """
        pattern = r'test/(\d+)'
        result = replace_unnamed_groups(pattern)
        expected = 'test/<var>'
        self.assertEqual(result, expected)

    def test_multiple_unnamed_groups_with_last_at_end(self):
        """
        Test multiple unnamed groups with the last one at the end.
        """
        pattern = r'test/(\d+)/detail/(\w+)'
        result = replace_unnamed_groups(pattern)
        expected = 'test/<var>/detail/<var>'
        self.assertEqual(result, expected)

    def test_unnamed_group_with_trailing_slash(self):
        """
        Test unnamed group before trailing slash.
        """
        pattern = r'test/(\d+)/'
        result = replace_unnamed_groups(pattern)
        expected = 'test/<var>/'
        self.assertEqual(result, expected)

    def test_unnamed_group_before_dollar(self):
        """
        Test unnamed group before $ anchor.
        """
        pattern = r'test/(\d+)$'
        result = replace_unnamed_groups(pattern)
        expected = 'test/<var>$'
        self.assertEqual(result, expected)

    def test_nested_unnamed_groups(self):
        """
        Test that nested unnamed groups are handled correctly.
        """
        pattern = r'^b/((x|y)\w+)$'
        result = replace_unnamed_groups(pattern)
        expected = '^b/<var>$'
        self.assertEqual(result, expected)

    def test_named_and_unnamed_groups_mixed(self):
        """
        Test pattern with both named and unnamed groups.
        Since replace_named_groups() is called first in practice,
        this tests the case where named groups are already replaced.
        """
        # After replace_named_groups() is called, the pattern would look like this:
        pattern = r'^<a>/b/(\w+)$'
        result = replace_unnamed_groups(pattern)
        expected = r'^<a>/b/<var>$'
        self.assertEqual(result, expected)

    def test_multiple_unnamed_groups_middle(self):
        """
        Test multiple unnamed groups not at the end.
        """
        pattern = r'^a/(\d+)/b/(\w+)/c/$'
        result = replace_unnamed_groups(pattern)
        expected = '^a/<var>/b/<var>/c/$'
        self.assertEqual(result, expected)

    def test_pattern_without_unnamed_groups(self):
        """
        Test that patterns without unnamed groups remain unchanged.
        """
        pattern = r'test/\d+/detail/'
        result = replace_unnamed_groups(pattern)
        expected = r'test/\d+/detail/'
        self.assertEqual(result, expected)

    def test_empty_pattern(self):
        """
        Test that empty pattern remains empty.
        """
        pattern = r''
        result = replace_unnamed_groups(pattern)
        expected = ''
        self.assertEqual(result, expected)


class SimplifyRegexIntegrationTests(SimpleTestCase):
    """
    Integration tests for the full simplify_regex() function.
    This tests the combination of replace_named_groups() and replace_unnamed_groups().
    """

    def test_bug_report_pattern(self):
        """
        Test the pattern from the original bug report.
        This was failing because the trailing named group was not being replaced.
        """
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
        result = simplify_regex(pattern)
        expected = '/entries/<pk>/relationships/<related_field>'
        self.assertEqual(result, expected)

    def test_django_rest_framework_pattern(self):
        """
        Test a typical Django REST Framework pattern.
        """
        pattern = r'^(?P<sport_slug>\w+)/athletes/(?P<athlete_slug>\w+)/$'
        result = simplify_regex(pattern)
        expected = '/<sport_slug>/athletes/<athlete_slug>/'
        self.assertEqual(result, expected)

    def test_mixed_named_and_unnamed_groups(self):
        """
        Test pattern with both named and unnamed groups.
        """
        pattern = r'^(?P<year>[0-9]{4})/(\d{2})/(?P<slug>[-\w]+)$'
        result = simplify_regex(pattern)
        expected = '/<year>/<var>/<slug>'
        self.assertEqual(result, expected)

    def test_trailing_unnamed_group(self):
        """
        Test unnamed group at the end of pattern.
        """
        pattern = r'^articles/(\d+)$'
        result = simplify_regex(pattern)
        expected = '/articles/<var>'
        self.assertEqual(result, expected)

    def test_simple_named_group_at_end(self):
        """
        Test simple named group at the end.
        """
        pattern = r'user/(?P<id>\d+)'
        result = simplify_regex(pattern)
        expected = '/user/<id>'
        self.assertEqual(result, expected)
