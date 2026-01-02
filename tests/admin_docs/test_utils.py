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
    Tests for replace_named_groups() function.
    """

    def test_replace_named_groups(self):
        """
        Test basic functionality of replace_named_groups.
        """
        tests = [
            # Basic named groups
            (r'^(?P<a>\w+)/b/(\w+)$', r'^<a>/b/(\w+)$'),
            (r'^(?P<a>\w+)/b/(?P<c>\w+)/$', r'^<a>/b/<c>/$'),
            # Trailing named group without trailing slash (issue case)
            (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
             r'entries/<pk>/relationships/<related_field>'),
            # Trailing named group with trailing slash
            (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/',
             r'entries/<pk>/relationships/<related_field>/'),
            # Multiple named groups without trailing characters
            (r'^(?P<a>\w+)/b/(?P<c>\w+)', r'^<a>/b/<c>'),
            # Single named group at the end
            (r'^test/(?P<id>\d+)$', r'^test/<id>$'),
            (r'^test/(?P<id>\d+)', r'^test/<id>'),
            # Named group with complex pattern
            (r'^(?P<slug>[-\w]+)$', r'^<slug>$'),
            (r'^(?P<slug>[-\w]+)', r'^<slug>'),
            # Nested parentheses
            (r'^(?P<a>(x|y))/b', r'^<a>/b'),
            (r'^(?P<a>(x|y))$', r'^<a>$'),
            # Multiple named groups in a row
            (r'^(?P<a>\w+)(?P<b>\w+)', r'^<a><b>'),
        ]

        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                result = replace_named_groups(pattern)
                self.assertEqual(
                    result, expected,
                    f"replace_named_groups({pattern!r}) returned {result!r}, expected {expected!r}"
                )

    def test_replace_unnamed_groups(self):
        """
        Test basic functionality of replace_unnamed_groups.
        Note: replace_unnamed_groups() should be called after replace_named_groups()
        in normal usage (as done in simplify_regex()), but we test it independently.
        """
        tests = [
            # Basic unnamed groups (no named groups in pattern)
            (r'^test/(\w+)$', r'^test/<var>$'),
            # Nested unnamed groups
            (r'^test/((x|y)\w+)$', r'^test/<var>$'),
            # Multiple unnamed groups
            (r'^(\w+)/(\w+)/$', r'^<var>/<var>/$'),
            # Unnamed group at the end without trailing characters (issue case)
            (r'^test/(\d+)', r'^test/<var>'),
            (r'entries/([^/.]+)', r'entries/<var>'),
        ]

        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                result = replace_unnamed_groups(pattern)
                self.assertEqual(
                    result, expected,
                    f"replace_unnamed_groups({pattern!r}) returned {result!r}, expected {expected!r}"
                )

    def test_simplify_regex(self):
        """
        Test the full simplify_regex() function which uses both
        replace_named_groups() and replace_unnamed_groups().
        """
        from django.contrib.admindocs.views import simplify_regex

        tests = [
            # Named and unnamed groups together
            (r'^(?P<a>\w+)/b/(\w+)$', r'/<a>/b/<var>'),
            # Trailing named group without trailing slash (main issue)
            (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
             r'/entries/<pk>/relationships/<related_field>'),
            # Complex pattern from the issue
            (r'^(?P<sport_slug>\w+)/athletes/(?P<athlete_slug>\w+)/$',
             r'/<sport_slug>/athletes/<athlete_slug>/'),
        ]

        for pattern, expected in tests:
            with self.subTest(pattern=pattern):
                result = simplify_regex(pattern)
                self.assertEqual(
                    result, expected,
                    f"simplify_regex({pattern!r}) returned {result!r}, expected {expected!r}"
                )
