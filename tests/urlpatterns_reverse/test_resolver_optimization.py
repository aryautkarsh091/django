"""
Tests for the get_resolver optimization to prevent multiple URLResolver constructions.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver
from django.urls.resolvers import _get_cached_resolver


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class GetResolverOptimizationTests(SimpleTestCase):
    """
    Tests to verify that get_resolver doesn't construct multiple URLResolver
    instances when called with None and settings.ROOT_URLCONF.
    """

    def setUp(self):
        # Clear caches before each test
        clear_url_caches()

    def tearDown(self):
        # Clear caches after each test
        clear_url_caches()

    def test_get_resolver_with_none_and_root_urlconf_returns_same_instance(self):
        """
        Test that calling get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        returns the same cached URLResolver instance.
        """
        # Call get_resolver with None (simulating early call before set_urlconf)
        resolver1 = get_resolver(None)

        # Call get_resolver with settings.ROOT_URLCONF (simulating call after set_urlconf)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same instance (cached)
        self.assertIs(resolver1, resolver2)

    def test_cached_resolver_cache_info(self):
        """
        Test that the internal _get_cached_resolver properly caches results.
        """
        # Clear cache
        clear_url_caches()

        # Get initial cache info
        initial_cache_info = _get_cached_resolver.cache_info()

        # Call get_resolver multiple times with None
        get_resolver(None)
        get_resolver(None)
        get_resolver(settings.ROOT_URLCONF)

        # Check cache info - should have 1 miss and 2 hits
        cache_info = _get_cached_resolver.cache_info()
        self.assertEqual(cache_info.hits, 2)
        self.assertEqual(cache_info.misses, 1)

    def test_different_urlconf_creates_different_resolver(self):
        """
        Test that different urlconf values create different resolver instances.
        """
        clear_url_caches()

        # Get resolver with default ROOT_URLCONF
        resolver1 = get_resolver(None)

        # Get resolver with a different urlconf
        resolver2 = get_resolver('urlpatterns_reverse.extra_urls')

        # They should be different instances
        self.assertIsNot(resolver1, resolver2)

    def test_clear_url_caches_clears_resolver_cache(self):
        """
        Test that clear_url_caches properly clears the _get_cached_resolver cache.
        """
        # Get a resolver
        resolver1 = get_resolver(None)

        # Clear caches
        clear_url_caches()

        # Get resolver again
        resolver2 = get_resolver(None)

        # They should be different instances (cache was cleared)
        self.assertIsNot(resolver1, resolver2)

    def test_get_resolver_normalizes_none_to_root_urlconf(self):
        """
        Test that get_resolver(None) normalizes to settings.ROOT_URLCONF
        before caching.
        """
        clear_url_caches()

        # Get the urlconf_name from resolvers created different ways
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Both should have the same urlconf_name
        self.assertEqual(resolver1.urlconf_name, settings.ROOT_URLCONF)
        self.assertEqual(resolver2.urlconf_name, settings.ROOT_URLCONF)

        # And they should be the same instance
        self.assertIs(resolver1, resolver2)
