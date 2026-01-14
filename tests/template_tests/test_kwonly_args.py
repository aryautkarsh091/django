"""
Regression tests for keyword-only arguments with defaults in template tags.

This test module specifically tests the fix for the issue where keyword-only
arguments with defaults in simple_tag and inclusion_tag decorators would raise
TemplateSyntaxError when trying to provide a value for them.

Additionally, it tests that duplicate keyword argument errors have the correct
error message ('multiple values' instead of 'unexpected keyword').
"""
from django.template import Context, Engine, TemplateSyntaxError
from django.test import SimpleTestCase


class KeywordOnlyArgsTests(SimpleTestCase):
    """
    Test keyword-only arguments with and without defaults in template tags.
    """

    def setUp(self):
        self.engine = Engine(app_dirs=True, libraries={
            'custom': 'template_tests.templatetags.custom',
            'inclusion': 'template_tests.templatetags.inclusion',
        })

    def test_simple_tag_kwonly_with_default_no_value(self):
        """Keyword-only arg with default should use default when not provided."""
        t = self.engine.from_string(
            '{% load custom %}{% simple_keyword_only_default %}'
        )
        self.assertEqual(
            t.render(Context({})),
            'simple_keyword_only_default - Expected result: 42'
        )

    def test_simple_tag_kwonly_with_default_with_value(self):
        """Keyword-only arg with default should accept provided value."""
        t = self.engine.from_string(
            '{% load custom %}{% simple_keyword_only_default kwarg=99 %}'
        )
        self.assertEqual(
            t.render(Context({})),
            'simple_keyword_only_default - Expected result: 99'
        )

    def test_simple_tag_kwonly_without_default_with_value(self):
        """Keyword-only arg without default should accept provided value."""
        t = self.engine.from_string(
            '{% load custom %}{% simple_keyword_only_param kwarg=37 %}'
        )
        self.assertEqual(
            t.render(Context({})),
            'simple_keyword_only_param - Expected result: 37'
        )

    def test_simple_tag_kwonly_without_default_missing_value(self):
        """Keyword-only arg without default should raise error when not provided."""
        msg = "'simple_keyword_only_param' did not receive value(s) for the argument(s): 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load custom %}{% simple_keyword_only_param %}'
            )

    def test_simple_tag_kwonly_duplicate_error_message(self):
        """Duplicate keyword arg should give 'multiple values' error, not 'unexpected keyword'."""
        msg = "'simple_keyword_only_param' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load custom %}{% simple_keyword_only_param kwarg=1 kwarg=2 %}'
            )

    def test_simple_tag_kwonly_with_default_duplicate_error_message(self):
        """Duplicate keyword arg with default should give 'multiple values' error."""
        msg = "'simple_keyword_only_default' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load custom %}{% simple_keyword_only_default kwarg=1 kwarg=2 %}'
            )

    def test_inclusion_tag_kwonly_with_default_no_value(self):
        """Inclusion tag: keyword-only arg with default should use default when not provided."""
        t = self.engine.from_string(
            '{% load inclusion %}{% inclusion_keyword_only_default %}'
        )
        self.assertEqual(
            t.render(Context({})),
            'inclusion_keyword_only_default - Expected result: 42\n'
        )

    def test_inclusion_tag_kwonly_with_default_with_value(self):
        """Inclusion tag: keyword-only arg with default should accept provided value."""
        t = self.engine.from_string(
            '{% load inclusion %}{% inclusion_keyword_only_default kwarg=99 %}'
        )
        self.assertEqual(
            t.render(Context({})),
            'inclusion_keyword_only_default - Expected result: 99\n'
        )

    def test_inclusion_tag_kwonly_without_default_with_value(self):
        """Inclusion tag: keyword-only arg without default should accept provided value."""
        t = self.engine.from_string(
            '{% load inclusion %}{% inclusion_keyword_only_param kwarg=37 %}'
        )
        self.assertEqual(
            t.render(Context({})),
            'inclusion_keyword_only_param - Expected result: 37\n'
        )

    def test_inclusion_tag_kwonly_without_default_missing_value(self):
        """Inclusion tag: keyword-only arg without default should raise error when not provided."""
        msg = "'inclusion_keyword_only_param' did not receive value(s) for the argument(s): 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load inclusion %}{% inclusion_keyword_only_param %}'
            )

    def test_inclusion_tag_kwonly_duplicate_error_message(self):
        """Inclusion tag: duplicate keyword arg should give 'multiple values' error."""
        msg = "'inclusion_keyword_only_param' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load inclusion %}{% inclusion_keyword_only_param kwarg=1 kwarg=2 %}'
            )

    def test_inclusion_tag_kwonly_with_default_duplicate_error_message(self):
        """Inclusion tag: duplicate keyword arg with default should give 'multiple values' error."""
        msg = "'inclusion_keyword_only_default' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load inclusion %}{% inclusion_keyword_only_default kwarg=1 kwarg=2 %}'
            )
