import unittest

from django.contrib.admindocs.utils import (
    docutils_is_available, parse_docstring, parse_rst,
    replace_named_groups, replace_unnamed_groups, trim_docstring,
)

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


class ReplaceNamedGroupsTests(AdminDocsSimpleTestCase):
    """
    Tests for replace_named_groups().
    """

    def test_single_named_group(self):
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        expected = r'^<a>/b/(\w+)$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_multiple_named_groups(self):
        pattern = r'^(?P<a>\w+)/b/(?P<c>\w+)/$'
        expected = r'^<a>/b/<c>/$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_named_group_with_nested_parentheses(self):
        pattern = r'^(?P<a>(x|y))/b'
        expected = r'^<a>/b'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_trailing_named_group_without_slash(self):
        """
        Test that trailing named groups are replaced correctly even without
        a trailing slash. This was the bug reported in the issue.
        """
        pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
        expected = r'entries/<pk>/relationships/<related_field>'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_single_trailing_named_group(self):
        """Test a simple pattern ending with a named group."""
        pattern = r'^test/(?P<id>\d+)$'
        expected = r'^test/<id>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_trailing_named_group_with_complex_pattern(self):
        """Test trailing named group with a more complex regex pattern."""
        pattern = r'^api/(?P<version>[v0-9]+)/(?P<resource>[^/.]+)$'
        expected = r'^api/<version>/<resource>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_trailing_named_group_with_character_class(self):
        """Test trailing named group with character class."""
        pattern = r'^users/(?P<username>[a-zA-Z0-9_-]+)$'
        expected = r'^users/<username>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_multiple_trailing_named_groups(self):
        """Test multiple named groups where the last one is at the end."""
        pattern = r'^(?P<first>\w+)/(?P<second>\w+)/(?P<third>\w+)$'
        expected = r'^<first>/<second>/<third>$'
        self.assertEqual(replace_named_groups(pattern), expected)

    def test_named_group_with_quantifiers_at_end(self):
        """Test named group with various quantifiers at the end of pattern."""
        test_cases = [
            (r'^test/(?P<id>\w+)$', r'^test/<id>$'),
            (r'^test/(?P<id>\w*)$', r'^test/<id>$'),
            (r'^test/(?P<id>\w?)$', r'^test/<id>$'),
            (r'^test/(?P<id>\w{3,5})$', r'^test/<id>$'),
        ]
        for pattern, expected in test_cases:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_named_groups(pattern), expected)


class ReplaceUnnamedGroupsTests(AdminDocsSimpleTestCase):
    """
    Tests for replace_unnamed_groups().
    """

    def test_single_unnamed_group(self):
        pattern = r'^(?P<a>\w+)/b/(\w+)$'
        expected = r'^(?P<a>\w+)/b/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_multiple_unnamed_groups(self):
        pattern = r'^(?P<a>\w+)/b/((x|y)\w+)$'
        expected = r'^(?P<a>\w+)/b/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_trailing_unnamed_group_without_slash(self):
        """
        Test that trailing unnamed groups are replaced correctly even without
        a trailing slash.
        """
        pattern = r'entries/(\d+)/relationships/(\w+)'
        expected = r'entries/<var>/relationships/<var>'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_single_trailing_unnamed_group(self):
        """Test a simple pattern ending with an unnamed group."""
        pattern = r'^test/(\d+)$'
        expected = r'^test/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_trailing_unnamed_group_with_complex_pattern(self):
        """Test trailing unnamed group with a more complex regex pattern."""
        pattern = r'^api/([v0-9]+)/([^/.]+)$'
        expected = r'^api/<var>/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_unnamed_group_with_nested_parentheses(self):
        """Test unnamed group with nested parentheses at the end."""
        pattern = r'^b/((x|y)\w+)$'
        expected = r'^b/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_mixed_named_and_unnamed_groups_trailing(self):
        """Test pattern with both named and unnamed groups, ending with unnamed."""
        pattern = r'^(?P<name>\w+)/test/(\d+)$'
        expected = r'^(?P<name>\w+)/test/<var>$'
        self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_unnamed_group_with_quantifiers_at_end(self):
        """Test unnamed group with various quantifiers at the end of pattern."""
        test_cases = [
            (r'^test/(\w+)$', r'^test/<var>$'),
            (r'^test/(\w*)$', r'^test/<var>$'),
            (r'^test/(\w?)$', r'^test/<var>$'),
            (r'^test/(\w{3,5})$', r'^test/<var>$'),
        ]
        for pattern, expected in test_cases:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_unnamed_groups(pattern), expected)
