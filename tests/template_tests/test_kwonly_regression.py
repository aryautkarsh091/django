"""
Regression tests for keyword-only arguments in custom template tags.

This test module verifies that keyword-only arguments with defaults
work correctly in both simple_tag and inclusion_tag decorators.
"""
from django.template import Context, Engine, TemplateSyntaxError
from django.test import SimpleTestCase

LIBRARIES = {
    'custom': 'template_tests.templatetags.custom',
    'inclusion': 'template_tests.templatetags.inclusion',
}


class KeywordOnlyArgumentTests(SimpleTestCase):
    """Tests for keyword-only arguments in template tags."""

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(app_dirs=True, libraries=LIBRARIES)
        super().setUpClass()

    def test_simple_tag_kwonly_with_default_can_be_overridden(self):
        """
        Keyword-only arguments with defaults should accept explicit values.
        Regression test for the bug where this raised:
        "'simple_tag' received unexpected keyword argument 'kwarg'"
        """
        template = self.engine.from_string(
            '{% load custom %}{% simple_keyword_only_default kwarg=99 %}'
        )
        result = template.render(Context({}))
        self.assertEqual(result, 'simple_keyword_only_default - Expected result: 99')

    def test_simple_tag_kwonly_with_default_uses_default(self):
        """Keyword-only arguments with defaults should use default when not provided."""
        template = self.engine.from_string(
            '{% load custom %}{% simple_keyword_only_default %}'
        )
        result = template.render(Context({}))
        self.assertEqual(result, 'simple_keyword_only_default - Expected result: 42')

    def test_simple_tag_kwonly_without_default_accepts_value(self):
        """Keyword-only arguments without defaults should accept explicit values."""
        template = self.engine.from_string(
            '{% load custom %}{% simple_keyword_only_param kwarg=37 %}'
        )
        result = template.render(Context({}))
        self.assertEqual(result, 'simple_keyword_only_param - Expected result: 37')

    def test_simple_tag_kwonly_duplicate_raises_correct_error(self):
        """
        Duplicate keyword arguments should raise correct error message.
        Regression test for the bug where this raised:
        "'simple_tag' received unexpected keyword argument 'kwarg'"
        instead of:
        "'simple_tag' received multiple values for keyword argument 'kwarg'"
        """
        msg = "'simple_keyword_only_param' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load custom %}{% simple_keyword_only_param kwarg=99 kwarg=100 %}'
            )

    def test_inclusion_tag_kwonly_with_default_can_be_overridden(self):
        """Keyword-only arguments with defaults work in inclusion tags."""
        template = self.engine.from_string(
            '{% load inclusion %}{% inclusion_keyword_only_default kwarg=99 %}'
        )
        result = template.render(Context({}))
        self.assertIn('inclusion_keyword_only_default - Expected result: 99', result)

    def test_inclusion_tag_kwonly_with_default_uses_default(self):
        """Keyword-only arguments with defaults use default in inclusion tags."""
        template = self.engine.from_string(
            '{% load inclusion %}{% inclusion_keyword_only_default %}'
        )
        result = template.render(Context({}))
        self.assertIn('inclusion_keyword_only_default - Expected result: 42', result)

    def test_inclusion_tag_kwonly_without_default_accepts_value(self):
        """Keyword-only arguments without defaults work in inclusion tags."""
        template = self.engine.from_string(
            '{% load inclusion %}{% inclusion_keyword_only_param kwarg=37 %}'
        )
        result = template.render(Context({}))
        self.assertIn('inclusion_keyword_only_param - Expected result: 37', result)

    def test_inclusion_tag_kwonly_duplicate_raises_correct_error(self):
        """Duplicate keyword arguments raise correct error in inclusion tags."""
        msg = "'inclusion_keyword_only_param' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                '{% load inclusion %}{% inclusion_keyword_only_param kwarg=99 kwarg=100 %}'
            )
