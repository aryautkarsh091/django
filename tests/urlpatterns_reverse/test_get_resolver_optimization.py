"""
Tests for the get_resolver() caching optimization.

This test ensures that get_resolver() doesn't create multiple URLResolver
instances when called with None before set_urlconf() and with
settings.ROOT_URLCONF after set_urlconf().
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import get_resolver, set_urlconf
from django.urls.base import clear_url_caches
from django.urls.resolvers import _get_resolver


class GetResolverOptimizationTests(SimpleTestCase):
    """
    Test that get_resolver() is optimized to avoid creating duplicate
    URLResolver instances.
    """

    def setUp(self):
        """Clear caches before each test."""
        clear_url_caches()

    def tearDown(self):
        """Clear caches and reset urlconf after each test."""
        clear_url_caches()
        set_urlconf(None)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_cache_with_none_and_explicit_urlconf(self):
        """
        Test that calling get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        returns the same cached URLResolver instance.

        This is the optimization: before a request is handled, reverse() calls
        get_resolver(get_urlconf()) which returns None. After a request is handled,
        set_urlconf(settings.ROOT_URLCONF) is called, and subsequent get_resolver()
        calls should use the same cached resolver instead of creating a new one.
        """
        # Simulate calling get_resolver before set_urlconf is called
        # (e.g., at import time)
        resolver1 = get_resolver(None)

        # Simulate what happens during request handling
        set_urlconf(settings.ROOT_URLCONF)

        # Simulate calling get_resolver after set_urlconf is called
        resolver2 = get_resolver(None)

        # Both should return the same cached instance
        self.assertIs(resolver1, resolver2,
                      "get_resolver should return the same instance before and "
                      "after set_urlconf when urlconf resolves to the same value")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_with_explicit_settings_root_urlconf(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached instance.
        """
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        self.assertIs(resolver1, resolver2,
                      "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) "
                      "should return the same cached instance")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_internal_get_resolver_called_once(self):
        """
        Test that _get_resolver is only called once for equivalent urlconf values.
        """
        # Clear caches to start fresh
        clear_url_caches()

        # Get cache info before any calls
        cache_info_before = _get_resolver.cache_info()

        # First call with None
        get_resolver(None)
        cache_info_after_first = _get_resolver.cache_info()

        # Should have 1 miss and 0 hits
        self.assertEqual(cache_info_after_first.misses - cache_info_before.misses, 1)
        self.assertEqual(cache_info_after_first.hits - cache_info_before.hits, 0)

        # Second call with None
        get_resolver(None)
        cache_info_after_second = _get_resolver.cache_info()

        # Should still have 1 miss, now 1 hit
        self.assertEqual(cache_info_after_second.misses - cache_info_before.misses, 1)
        self.assertEqual(cache_info_after_second.hits - cache_info_before.hits, 1)

        # Third call with explicit settings.ROOT_URLCONF
        get_resolver(settings.ROOT_URLCONF)
        cache_info_after_third = _get_resolver.cache_info()

        # Should still have 1 miss, now 2 hits
        self.assertEqual(cache_info_after_third.misses - cache_info_before.misses, 1)
        self.assertEqual(cache_info_after_third.hits - cache_info_before.hits, 2)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_different_urlconf(self):
        """
        Test that get_resolver creates separate instances for different urlconfs.
        """
        resolver1 = get_resolver('urlpatterns_reverse.urls')
        resolver2 = get_resolver('urlpatterns_reverse.namespace_urls')

        self.assertIsNot(resolver1, resolver2,
                         "get_resolver should return different instances for "
                         "different urlconf values")

        # Verify they have different urlconf_name
        self.assertNotEqual(resolver1.urlconf_name, resolver2.urlconf_name)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_clear_url_caches_clears_resolver_cache(self):
        """
        Test that clear_url_caches() properly clears the _get_resolver cache.
        """
        # Get a resolver to populate the cache
        resolver1 = get_resolver(None)

        # Clear the caches
        clear_url_caches()

        # Get a resolver again - should be a new instance
        resolver2 = get_resolver(None)

        # They should not be the same instance since cache was cleared
        self.assertIsNot(resolver1, resolver2,
                         "After clear_url_caches(), get_resolver should return "
                         "a new instance")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_with_set_urlconf_none(self):
        """
        Test that get_resolver works correctly after set_urlconf(None).
        """
        # Set a specific urlconf
        set_urlconf('urlpatterns_reverse.namespace_urls')

        # get_resolver with None should still use settings.ROOT_URLCONF
        # not the thread-local urlconf
        resolver = get_resolver(None)
        self.assertEqual(resolver.urlconf_name, 'urlpatterns_reverse.urls')

        # Reset
        set_urlconf(None)

        # Should still work
        resolver2 = get_resolver(None)
        self.assertEqual(resolver2.urlconf_name, 'urlpatterns_reverse.urls')
