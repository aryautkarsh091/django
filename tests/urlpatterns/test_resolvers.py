from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_urlconf, set_urlconf
from django.urls.resolvers import RegexPattern, RoutePattern, get_resolver
from django.utils.translation import gettext_lazy as _


class RegexPatternTests(SimpleTestCase):

    def test_str(self):
        self.assertEqual(str(RegexPattern(_('^translated/$'))), '^translated/$')


class RoutePatternTests(SimpleTestCase):

    def test_str(self):
        self.assertEqual(str(RoutePattern(_('translated/'))), 'translated/')


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class GetResolverCachingTests(SimpleTestCase):
    """
    Tests that get_resolver properly caches URLResolver instances to avoid
    creating multiple resolvers for the same URLconf.
    """

    def setUp(self):
        # Clear caches before each test
        clear_url_caches()
        # Clear any thread-local urlconf
        set_urlconf(None)

    def tearDown(self):
        # Clean up after each test
        clear_url_caches()
        set_urlconf(None)

    def test_get_resolver_caches_with_none_and_root_urlconf(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached URLResolver instance.

        This is the core optimization: when get_urlconf() returns None (e.g.,
        at import time before request handling), get_resolver should normalize
        it to settings.ROOT_URLCONF before caching, avoiding duplicate
        URLResolver instances.
        """
        # Simulate calling get_resolver before request handling (urlconf is None)
        # This happens when reverse() or other URL functions are called at import time
        resolver1 = get_resolver(None)

        # Simulate calling get_resolver during request handling
        # BaseHandler.get_response() calls set_urlconf(settings.ROOT_URLCONF)
        from django.conf import settings
        set_urlconf(settings.ROOT_URLCONF)

        # Now get_urlconf() returns settings.ROOT_URLCONF
        self.assertEqual(get_urlconf(), settings.ROOT_URLCONF)

        # get_resolver should return the same cached instance
        resolver2 = get_resolver(get_urlconf())

        # These should be the exact same object (cached)
        self.assertIs(resolver1, resolver2,
                      "get_resolver should return the same cached instance for "
                      "None and settings.ROOT_URLCONF to avoid expensive "
                      "URLResolver._populate() calls")

    def test_get_resolver_explicit_urlconf(self):
        """
        Test that get_resolver with an explicit different urlconf creates
        a separate cached instance.
        """
        from django.conf import settings

        # Get resolver for default ROOT_URLCONF
        resolver1 = get_resolver(None)

        # Get resolver for a different urlconf
        different_urlconf = 'urlpatterns_reverse.erroneous_urls'
        resolver2 = get_resolver(different_urlconf)

        # These should be different instances
        self.assertIsNot(resolver1, resolver2,
                         "Different urlconfs should create different resolver instances")

        # But getting the same different urlconf again should be cached
        resolver3 = get_resolver(different_urlconf)
        self.assertIs(resolver2, resolver3,
                      "Same urlconf should return cached instance")
