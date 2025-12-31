"""
Regression tests for keyword-only arguments with defaults in simple_tag and inclusion_tag.
Tests for bug where keyword-only arguments with defaults raise TemplateSyntaxError.
"""
from django.template import Context, Engine, TemplateSyntaxError
from django.test import SimpleTestCase


class KeywordOnlyArgsTests(SimpleTestCase):
    """Tests for keyword-only arguments with defaults in template tags."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(app_dirs=True, libraries={
            'custom': 'template_tests.templatetags.custom',
            'inclusion': 'template_tests.templatetags.inclusion',
        })
        super().setUpClass()

    def test_simple_tag_kwonly_with_default_supplied(self):
        """
        Keyword-only argument with default can be supplied a value.
        This was previously raising "unexpected keyword argument" error.
        """
        t = self.engine.from_string("{% load custom %}{% simple_keyword_only_default kwarg=99 %}")
        result = t.render(Context({}))
        self.assertEqual(result, 'simple_keyword_only_default - Expected result: 99')

    def test_simple_tag_kwonly_with_default_not_supplied(self):
        """Keyword-only argument with default uses default when not supplied."""
        t = self.engine.from_string("{% load custom %}{% simple_keyword_only_default %}")
        result = t.render(Context({}))
        self.assertEqual(result, 'simple_keyword_only_default - Expected result: 42')

    def test_simple_tag_kwonly_required_duplicate_error(self):
        """
        Duplicate keyword-only argument raises correct error message.
        Should say "multiple values" not "unexpected keyword argument".
        """
        msg = "'simple_kwonly_required' received multiple values for keyword argument 'greeting'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string('{% load custom %}{% simple_kwonly_required greeting="hi" greeting="hello" %}')

    def test_inclusion_tag_kwonly_with_default_supplied(self):
        """Inclusion tag keyword-only argument with default can be supplied a value."""
        t = self.engine.from_string("{% load inclusion %}{% inclusion_keyword_only_default kwarg=99 %}")
        result = t.render(Context({}))
        self.assertEqual(result.strip(), 'inclusion_keyword_only_default - Expected result: 99')

    def test_inclusion_tag_kwonly_with_default_not_supplied(self):
        """Inclusion tag keyword-only argument with default uses default when not supplied."""
        t = self.engine.from_string("{% load inclusion %}{% inclusion_keyword_only_default %}")
        result = t.render(Context({}))
        self.assertEqual(result.strip(), 'inclusion_keyword_only_default - Expected result: 42')

    def test_simple_tag_kwonly_required_missing(self):
        """Required keyword-only argument raises proper error when missing."""
        msg = "'simple_keyword_only_param' did not receive value(s) for the argument(s): 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string('{% load custom %}{% simple_keyword_only_param %}')

    def test_inclusion_tag_kwonly_required_missing(self):
        """Required keyword-only argument in inclusion tag raises proper error when missing."""
        msg = "'inclusion_keyword_only_param' did not receive value(s) for the argument(s): 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string('{% load inclusion %}{% inclusion_keyword_only_param %}')

    def test_simple_tag_kwonly_unexpected_keyword(self):
        """Unexpected keyword argument still raises proper error."""
        msg = "'simple_keyword_only_default' received unexpected keyword argument 'unknown'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string('{% load custom %}{% simple_keyword_only_default unknown=99 %}')

    def test_inclusion_tag_kwonly_unexpected_keyword(self):
        """Unexpected keyword argument in inclusion tag still raises proper error."""
        msg = "'inclusion_keyword_only_default' received unexpected keyword argument 'unknown'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string('{% load inclusion %}{% inclusion_keyword_only_default unknown=99 %}')
