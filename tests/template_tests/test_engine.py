import os

from django.core.exceptions import ImproperlyConfigured
from django.template import Context
from django.template.engine import Engine
from django.test import SimpleTestCase, override_settings

from .utils import ROOT, TEMPLATE_DIR

OTHER_DIR = os.path.join(ROOT, 'other_templates')


class RenderToStringTest(SimpleTestCase):

    def setUp(self):
        self.engine = Engine(dirs=[TEMPLATE_DIR])

    def test_basic_context(self):
        self.assertEqual(
            self.engine.render_to_string('test_context.html', {'obj': 'test'}),
            'obj:test\n',
        )

    def test_autoescape_off(self):
        """
        Engine.render_to_string() should honor the autoescape attribute.
        """
        engine_autoescape_off = Engine(dirs=[TEMPLATE_DIR], autoescape=False)
        html_content = '<script>alert("XSS")</script>'
        # With autoescape=False, HTML should not be escaped
        output = engine_autoescape_off.render_to_string(
            'test_autoescape.html',
            {'html_content': html_content}
        )
        self.assertEqual(output, html_content)

    def test_autoescape_on(self):
        """
        Engine.render_to_string() should honor the autoescape attribute.
        """
        engine_autoescape_on = Engine(dirs=[TEMPLATE_DIR], autoescape=True)
        html_content = '<script>alert("XSS")</script>'
        # With autoescape=True (default), HTML should be escaped
        output = engine_autoescape_on.render_to_string(
            'test_autoescape.html',
            {'html_content': html_content}
        )
        self.assertEqual(output, '&lt;script&gt;alert(&quot;XSS&quot;)&lt;/script&gt;')

    def test_autoescape_off_with_context_input(self):
        """
        When a Context object is passed to render_to_string(), its autoescape
        setting should be preserved (not overridden by the engine's setting).
        """
        engine_autoescape_off = Engine(dirs=[TEMPLATE_DIR], autoescape=False)
        html_content = '<script>alert("XSS")</script>'
        # Create a Context with autoescape=True (different from engine's False)
        context = Context({'html_content': html_content}, autoescape=True)
        # The Context's autoescape=True should be honored
        output = engine_autoescape_off.render_to_string('test_autoescape.html', context)
        self.assertEqual(output, '&lt;script&gt;alert(&quot;XSS&quot;)&lt;/script&gt;')


class GetDefaultTests(SimpleTestCase):

    @override_settings(TEMPLATES=[])
    def test_no_engines_configured(self):
        msg = 'No DjangoTemplates backend is configured.'
        with self.assertRaisesMessage(ImproperlyConfigured, msg):
            Engine.get_default()

    @override_settings(TEMPLATES=[{
        'NAME': 'default',
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'OPTIONS': {'file_charset': 'abc'},
    }])
    def test_single_engine_configured(self):
        self.assertEqual(Engine.get_default().file_charset, 'abc')

    @override_settings(TEMPLATES=[{
        'NAME': 'default',
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'OPTIONS': {'file_charset': 'abc'},
    }, {
        'NAME': 'other',
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'OPTIONS': {'file_charset': 'def'},
    }])
    def test_multiple_engines_configured(self):
        self.assertEqual(Engine.get_default().file_charset, 'abc')


class LoaderTests(SimpleTestCase):

    def test_origin(self):
        engine = Engine(dirs=[TEMPLATE_DIR], debug=True)
        template = engine.get_template('index.html')
        self.assertEqual(template.origin.template_name, 'index.html')

    def test_loader_priority(self):
        """
        #21460 -- The order of template loader works.
        """
        loaders = [
            'django.template.loaders.filesystem.Loader',
            'django.template.loaders.app_directories.Loader',
        ]
        engine = Engine(dirs=[OTHER_DIR, TEMPLATE_DIR], loaders=loaders)
        template = engine.get_template('priority/foo.html')
        self.assertEqual(template.render(Context()), 'priority\n')

    def test_cached_loader_priority(self):
        """
        The order of template loader works. Refs #21460.
        """
        loaders = [
            ('django.template.loaders.cached.Loader', [
                'django.template.loaders.filesystem.Loader',
                'django.template.loaders.app_directories.Loader',
            ]),
        ]
        engine = Engine(dirs=[OTHER_DIR, TEMPLATE_DIR], loaders=loaders)

        template = engine.get_template('priority/foo.html')
        self.assertEqual(template.render(Context()), 'priority\n')

        template = engine.get_template('priority/foo.html')
        self.assertEqual(template.render(Context()), 'priority\n')
