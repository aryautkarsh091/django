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
        engine_without_autoescape = Engine(autoescape=False)
        template_string = '{{ var }}'
        template = engine_without_autoescape.from_string(template_string)
        # Test with render_to_string using from_string (which doesn't need dirs)
        output = engine_without_autoescape.from_string(template_string).render(
            Context({'var': '<h1>Hello</h1>'}, autoescape=False)
        )
        self.assertEqual(output, '<h1>Hello</h1>')

        # Now create an engine with autoescape=False and use render_to_string
        # by creating a template from string since we don't have template files
        engine_no_escape = Engine(autoescape=False, loaders=[
            ('django.template.loaders.locmem.Loader', {
                'test_autoescape.html': '{{ var }}',
            }),
        ])
        output = engine_no_escape.render_to_string(
            'test_autoescape.html',
            {'var': '<h1>Hello</h1>'}
        )
        self.assertEqual(output, '<h1>Hello</h1>')

    def test_autoescape_on(self):
        """
        Engine.render_to_string() should honor autoescape=True (default).
        """
        engine_with_autoescape = Engine(autoescape=True, loaders=[
            ('django.template.loaders.locmem.Loader', {
                'test_autoescape.html': '{{ var }}',
            }),
        ])
        output = engine_with_autoescape.render_to_string(
            'test_autoescape.html',
            {'var': '<h1>Hello</h1>'}
        )
        self.assertEqual(output, '&lt;h1&gt;Hello&lt;/h1&gt;')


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
