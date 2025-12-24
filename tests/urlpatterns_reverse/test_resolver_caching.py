"""
Tests for URLResolver caching optimization.

This ensures that get_resolver() doesn't create multiple URLResolver instances
when called with None vs settings.ROOT_URLCONF.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver, set_urlconf, get_urlconf
from django.urls.resolvers import _get_resolver_cached


class GetResolverCachingTests(SimpleTestCase):
    """
    Tests to verify that get_resolver doesn't create duplicate URLResolver
    instances when called before and after set_urlconf().
    """

    def setUp(self):
        # Clear any existing caches before each test
        clear_url_caches()
        set_urlconf(None)

    def tearDown(self):
        # Clean up after each test
        clear_url_caches()
        set_urlconf(None)

    def test_get_resolver_returns_same_instance_with_none_and_root_urlconf(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached instance.
        """
        # First call with None (before set_urlconf is called)
        resolver_none = get_resolver(None)

        # Second call with explicit ROOT_URLCONF
        resolver_explicit = get_resolver(settings.ROOT_URLCONF)

        # They should be the same instance
        self.assertIs(resolver_none, resolver_explicit)

    def test_get_resolver_uses_cached_instance_after_set_urlconf(self):
        """
        Test that calling get_resolver before and after set_urlconf
        uses the same cached URLResolver instance.
        """
        # Simulate calling reverse at import time (before request handling)
        # This calls get_urlconf() which returns None
        urlconf_before = get_urlconf()
        self.assertIsNone(urlconf_before)
        resolver_before = get_resolver(urlconf_before)

        # Simulate request handling which calls set_urlconf
        set_urlconf(settings.ROOT_URLCONF)

        # Now get_urlconf returns settings.ROOT_URLCONF
        urlconf_after = get_urlconf()
        self.assertEqual(urlconf_after, settings.ROOT_URLCONF)
        resolver_after = get_resolver(urlconf_after)

        # They should be the same instance (optimization working)
        self.assertIs(resolver_before, resolver_after)

    def test_internal_cache_uses_normalized_urlconf(self):
        """
        Test that the internal _get_resolver_cached function is called
        with the normalized urlconf value.
        """
        # Clear cache to get accurate cache info
        clear_url_caches()

        # Check initial cache state
        cache_info_before = _get_resolver_cached.cache_info()
        initial_hits = cache_info_before.hits
        initial_misses = cache_info_before.misses

        # First call with None
        get_resolver(None)
        cache_info_after_first = _get_resolver_cached.cache_info()
        self.assertEqual(cache_info_after_first.misses, initial_misses + 1)

        # Second call with settings.ROOT_URLCONF should hit cache
        get_resolver(settings.ROOT_URLCONF)
        cache_info_after_second = _get_resolver_cached.cache_info()
        self.assertEqual(cache_info_after_second.hits, initial_hits + 1)
        self.assertEqual(cache_info_after_second.misses, initial_misses + 1)

    def test_different_urlconf_creates_different_resolver(self):
        """
        Test that different urlconf values create different resolver instances.
        """
        # Get resolver with default ROOT_URLCONF
        resolver_default = get_resolver(None)

        # Get resolver with a different urlconf string
        # We'll use the test's secondary urlconf
        resolver_custom = get_resolver('urlpatterns_reverse.erroneous_urls')

        # They should be different instances
        self.assertIsNot(resolver_default, resolver_custom)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_respects_override_settings(self):
        """
        Test that get_resolver properly uses overridden ROOT_URLCONF settings.
        """
        clear_url_caches()

        # Call with None, should use the overridden ROOT_URLCONF
        resolver_none = get_resolver(None)

        # Verify it's using the correct urlconf
        self.assertEqual(resolver_none.urlconf_name, 'urlpatterns_reverse.urls')

        # Call with explicit urlconf should return same instance
        resolver_explicit = get_resolver('urlpatterns_reverse.urls')
        self.assertIs(resolver_none, resolver_explicit)

    def test_clear_url_caches_clears_resolver_cache(self):
        """
        Test that clear_url_caches properly clears the resolver cache.
        """
        # Create a cached resolver
        resolver_before = get_resolver(None)

        # Clear caches
        clear_url_caches()

        # Get resolver again - should be a new instance
        resolver_after = get_resolver(None)

        # They should be different instances (cache was cleared)
        self.assertIsNot(resolver_before, resolver_after)

        # But they should have the same urlconf_name
        self.assertEqual(resolver_before.urlconf_name, resolver_after.urlconf_name)
