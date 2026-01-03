import unittest

from django.contrib.admindocs.utils import (
    docutils_is_available, parse_docstring, parse_rst, replace_named_groups,
    replace_unnamed_groups, trim_docstring,
)
from django.test import SimpleTestCase

from .tests import AdminDocsSimpleTestCase


@unittest.skipUnless(docutils_is_available, "no docutils installed.")
class TestUtils(AdminDocsSimpleTestCase):
    """
    This __doc__ output is required for testing. I copied this example from
    `admindocs` documentation. (TITLE)

    Display an individual :model:`myapp.MyModel`.

    **Context**

    ``RequestContext``

    ``mymodel``
        An instance of :model:`myapp.MyModel`.

    **Template:**

    :template:`myapp/my_template.html` (DESCRIPTION)

    some_metadata: some data
    """
    def setUp(self):
        self.docstring = self.__doc__

    def test_trim_docstring(self):
        trim_docstring_output = trim_docstring(self.docstring)
        trimmed_docstring = (
            'This __doc__ output is required for testing. I copied this '
            'example from\n`admindocs` documentation. (TITLE)\n\n'
            'Display an individual :model:`myapp.MyModel`.\n\n'
            '**Context**\n\n``RequestContext``\n\n``mymodel``\n'
            '    An instance of :model:`myapp.MyModel`.\n\n'
            '**Template:**\n\n:template:`myapp/my_template.html` '
            '(DESCRIPTION)\n\nsome_metadata: some data'
        )
        self.assertEqual(trim_docstring_output, trimmed_docstring)

    def test_parse_docstring(self):
        title, description, metadata = parse_docstring(self.docstring)
        docstring_title = (
            'This __doc__ output is required for testing. I copied this example from\n'
            '`admindocs` documentation. (TITLE)'
        )
        docstring_description = (
            'Display an individual :model:`myapp.MyModel`.\n\n'
            '**Context**\n\n``RequestContext``\n\n``mymodel``\n'
            '    An instance of :model:`myapp.MyModel`.\n\n'
            '**Template:**\n\n:template:`myapp/my_template.html` '
            '(DESCRIPTION)'
        )
        self.assertEqual(title, docstring_title)
        self.assertEqual(description, docstring_description)
        self.assertEqual(metadata, {'some_metadata': 'some data'})

    def test_title_output(self):
        title, description, metadata = parse_docstring(self.docstring)
        title_output = parse_rst(title, 'model', 'model:admindocs')
        self.assertIn('TITLE', title_output)
        title_rendered = (
            '<p>This __doc__ output is required for testing. I copied this '
            'example from\n<a class="reference external" '
            'href="/admindocs/models/admindocs/">admindocs</a> documentation. '
            '(TITLE)</p>\n'
        )
        self.assertHTMLEqual(title_output, title_rendered)

    def test_description_output(self):
        title, description, metadata = parse_docstring(self.docstring)
        description_output = parse_rst(description, 'model', 'model:admindocs')
        description_rendered = (
            '<p>Display an individual <a class="reference external" '
            'href="/admindocs/models/myapp.mymodel/">myapp.MyModel</a>.</p>\n'
            '<p><strong>Context</strong></p>\n<p><tt class="docutils literal">'
            'RequestContext</tt></p>\n<dl class="docutils">\n<dt><tt class="'
            'docutils literal">mymodel</tt></dt>\n<dd>An instance of <a class="'
            'reference external" href="/admindocs/models/myapp.mymodel/">'
            'myapp.MyModel</a>.</dd>\n</dl>\n<p><strong>Template:</strong></p>'
            '\n<p><a class="reference external" href="/admindocs/templates/'
            'myapp/my_template.html/">myapp/my_template.html</a> (DESCRIPTION)'
            '</p>\n'
        )
        self.assertHTMLEqual(description_output, description_rendered)

    def test_initial_header_level(self):
        header = 'should be h3...\n\nHeader\n------\n'
        output = parse_rst(header, 'header')
        self.assertIn('<h3>Header</h3>', output)

    def test_parse_rst(self):
        """
        parse_rst() should use `cmsreference` as the default role.
        """
        markup = '<p><a class="reference external" href="/admindocs/%s">title</a></p>\n'
        self.assertEqual(parse_rst('`title`', 'model'), markup % 'models/title/')
        self.assertEqual(parse_rst('`title`', 'view'), markup % 'views/title/')
        self.assertEqual(parse_rst('`title`', 'template'), markup % 'templates/title/')
        self.assertEqual(parse_rst('`title`', 'filter'), markup % 'filters/#title')
        self.assertEqual(parse_rst('`title`', 'tag'), markup % 'tags/#title')

    def test_publish_parts(self):
        """
        Django shouldn't break the default role for interpreted text
        when ``publish_parts`` is used directly, by setting it to
        ``cmsreference`` (#6681).
        """
        import docutils
        self.assertNotEqual(docutils.parsers.rst.roles.DEFAULT_INTERPRETED_ROLE, 'cmsreference')
        source = 'reST, `interpreted text`, default role.'
        markup = '<p>reST, <cite>interpreted text</cite>, default role.</p>\n'
        parts = docutils.core.publish_parts(source=source, writer_name="html4css1")
        self.assertEqual(parts['fragment'], markup)


class TestReplaceNamedGroups(SimpleTestCase):
    """
    Tests for replace_named_groups() function.
    """
    def test_replace_named_groups_basic(self):
        """
        Test basic named group replacement.
        """
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        expected = r'^<a>/b/(\w+)$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_multiple(self):
        """
        Test replacing multiple named groups.
        """
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)/$'
        expected = r'^<a>/b/<c>/$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_trailing_without_slash(self):
        """
        Test that trailing named groups without a trailing slash are replaced.
        This is a regression test for the bug where the final named group
        wasn't replaced when the pattern didn't end with a trailing character.
        """
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
        expected = r'entries/<pk>/relationships/<related_field>'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_trailing_with_dollar(self):
        """
        Test that trailing named groups with $ are replaced correctly.
        """
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)$'
        expected = r'^<a>/b/<c>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_single_trailing(self):
        """
        Test single named group at the end of pattern.
        """
        pattern = r'^books/(?P<id>\d+)$'
        expected = r'^books/<id>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_nested(self):
        """
        Test nested groups are handled correctly.
        """
        pattern = r'^(?P<a>(x|y))/b$'
        expected = r'^<a>/b$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_complex_pattern(self):
        """
        Test complex pattern with multiple named groups.
        """
        pattern = r'^api/(?P<version>v\d+)/users/(?P<user_id>\d+)/posts/(?P<post_id>[a-z0-9-]+)$'
        expected = r'^api/<version>/users/<user_id>/posts/<post_id>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_escaped_parentheses(self):
        """
        Test that escaped parentheses are handled correctly.
        """
        pattern = r'^(?P<a>\(test\))/b$'
        expected = r'^<a>/b$'
        self.assertEqual(replace_named_groups(pattern), expected)


class TestReplaceUnnamedGroups(SimpleTestCase):
    """
    Tests for replace_unnamed_groups() function.
    Note: This function is typically called after replace_named_groups(),
    so named groups should already be replaced before testing this function.
    """
    def test_replace_unnamed_groups_basic(self):
        """
        Test basic unnamed group replacement.
        Named groups should be replaced first in real usage.
        """
        # First replace named groups
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        pattern = replace_named_groups(pattern)
        # Then replace unnamed groups
        expected = r'^<a>/b/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_replace_unnamed_groups_nested(self):
        """
        Test nested unnamed groups.
        Named groups should be replaced first in real usage.
        """
        # First replace named groups
        pattern = r'^(?P<a>\w+)/b/((x|y)\w+)$'
        pattern = replace_named_groups(pattern)
        # Then replace unnamed groups
        expected = r'^<a>/b/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_replace_unnamed_groups_multiple(self):
        """
        Test multiple unnamed groups without named groups.
        """
        pattern = r'^(\w+)/(\d+)$'
        expected = r'^<var>/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_replace_unnamed_groups_trailing(self):
        """
        Test unnamed group at the end without trailing character.
        Regression test for the same bug that affected replace_named_groups.
        """
        pattern = r'^test/(\w+)'
        expected = r'^test/<var>'
        self.assertEqual(replace_unnamed_groups(pattern), expected)
