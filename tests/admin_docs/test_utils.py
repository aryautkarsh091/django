import unittest

from django.contrib.admindocs.utils import (
    docutils_is_available, parse_docstring, parse_rst,
    replace_named_groups, replace_unnamed_groups, trim_docstring,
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


class ReplaceNamedGroupsTests(SimpleTestCase):
    """
    Tests for named group replacement in regex patterns.
    """

    def test_replace_named_groups(self):
        """
        replace_named_groups() should replace named groups with their names.
        """
        tests = [
            # pattern, expected
            (r'^(?P<a>\w+)/b/(\w+)$', r'^<a>/b/(\w+)$'),
            (r'^(?P<a>\w+)/b/(?P<c>\w+)/$', r'^<a>/b/<c>/$'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_trailing_group(self):
        """
        replace_named_groups() should replace trailing named groups without
        a trailing slash.
        """
        tests = [
            (
                r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
                r'entries/<pk>/relationships/<related_field>',
            ),
            (
                r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/',
                r'entries/<pk>/relationships/<related_field>/',
            ),
            (r'^(?P<name>\w+)$', r'^<name>$'),
            (r'(?P<year>\d{4})$', r'<year>$'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_named_groups(pattern), expected)

    def test_replace_named_groups_nested_parentheses(self):
        """
        replace_named_groups() should handle nested parentheses in named groups.
        """
        tests = [
            (r'^(?P<a>(x|y))/b/$', r'^<a>/b/$'),
            (r'^(?P<a>(x|y))/b$', r'^<a>/b$'),
            (r'(?P<mixed>(foo|bar)\w+)$', r'<mixed>$'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_named_groups(pattern), expected)


class ReplaceUnnamedGroupsTests(SimpleTestCase):
    """
    Tests for unnamed group replacement in regex patterns.
    """

    def test_replace_unnamed_groups(self):
        """
        replace_unnamed_groups() should replace unnamed groups with <var>.
        """
        tests = [
            (r'^(?P<a>\w+)/b/(\w+)$', r'^(?P<a>\w+)/b/<var>$'),
            (r'^(?P<a>\w+)/b/((x|y)\w+)$', r'^(?P<a>\w+)/b/<var>$'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_replace_unnamed_groups_trailing_group(self):
        """
        replace_unnamed_groups() should replace trailing unnamed groups without
        a trailing slash.
        """
        tests = [
            (r'entries/(\w+)/relationships/(\w+)', r'entries/<var>/relationships/<var>'),
            (r'entries/(\w+)/relationships/(\w+)/', r'entries/<var>/relationships/<var>/'),
            (r'^(\w+)$', r'^<var>$'),
            (r'(\d{4})$', r'<var>$'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_replace_unnamed_groups_nested_parentheses(self):
        """
        replace_unnamed_groups() should handle nested parentheses.
        """
        tests = [
            (r'^b/((x|y)\w+)$', r'^b/<var>$'),
            (r'((foo|bar)\w+)$', r'<var>$'),
            (r'^a/((x|y))$', r'^a/<var>$'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_unnamed_groups(pattern), expected)

    def test_replace_unnamed_groups_multiple(self):
        """
        replace_unnamed_groups() should handle multiple unnamed groups.
        """
        tests = [
            (r'^(\w+)/b/(\w+)$', r'^<var>/b/<var>$'),
            (r'(\d+)/(\w+)/(\d+)', r'<var>/<var>/<var>'),
        ]
        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                self.assertEqual(replace_unnamed_groups(pattern), expected)
