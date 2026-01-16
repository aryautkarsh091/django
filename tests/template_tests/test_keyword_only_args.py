"""
Regression tests for keyword-only arguments in template tags.

Test that keyword-only arguments with defaults work correctly in simple_tag
and inclusion_tag decorators.

Refs: Issue where keyword-only arguments with defaults raised
TemplateSyntaxError when provided with values.
"""
from django.template import Context, Engine, TemplateSyntaxError
from django.test import SimpleTestCase

LIBRARIES = {
    'custom': 'template_tests.templatetags.custom',
    'inclusion': 'template_tests.templatetags.inclusion',
}


class KeywordOnlyArgsTests(SimpleTestCase):
    """
    Test that keyword-only arguments work correctly in template tags,
    particularly when they have default values.
    """

    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(app_dirs=True, libraries=LIBRARIES)
        super().setUpClass()

    def test_simple_tag_keyword_only_with_default_accepts_value(self):
        """
        A simple tag with a keyword-only parameter that has a default value
        should accept an explicit value for that parameter.
        """
        template = self.engine.from_string(
            "{% load custom %}{% simple_keyword_only_default kwarg=99 %}"
        )
        self.assertEqual(
            template.render(Context({})),
            "simple_keyword_only_default - Expected result: 99"
        )

    def test_simple_tag_keyword_only_with_default_uses_default(self):
        """
        A simple tag with a keyword-only parameter that has a default value
        should use that default when not provided.
        """
        template = self.engine.from_string(
            "{% load custom %}{% simple_keyword_only_default %}"
        )
        self.assertEqual(
            template.render(Context({})),
            "simple_keyword_only_default - Expected result: 42"
        )

    def test_simple_tag_keyword_only_duplicate_raises_correct_error(self):
        """
        Providing the same keyword argument twice should raise a
        TemplateSyntaxError with a message about 'multiple values'.
        """
        msg = "'simple_keyword_only_param' received multiple values for keyword argument 'kwarg'"
        with self.assertRaisesMessage(TemplateSyntaxError, msg):
            self.engine.from_string(
                "{% load custom %}{% simple_keyword_only_param kwarg='hi' kwarg='hello' %}"
            )

    def test_inclusion_tag_keyword_only_with_default_accepts_value(self):
        """
        An inclusion tag with a keyword-only parameter that has a default value
        should accept an explicit value for that parameter.
        """
        template = self.engine.from_string(
            "{% load inclusion %}{% inclusion_keyword_only_default kwarg=99 %}"
        )
        self.assertEqual(
            template.render(Context({})),
            "inclusion_keyword_only_default - Expected result: 99\n"
        )

    def test_inclusion_tag_keyword_only_with_default_uses_default(self):
        """
        An inclusion tag with a keyword-only parameter that has a default value
        should use that default when not provided.
        """
        template = self.engine.from_string(
            "{% load inclusion %}{% inclusion_keyword_only_default %}"
        )
        self.assertEqual(
            template.render(Context({})),
            "inclusion_keyword_only_default - Expected result: 42\n"
        )
