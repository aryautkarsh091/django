"""
Tests for get_resolver optimization to prevent multiple URLResolver instances.
"""
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches
from django.urls.resolvers import _get_cached_resolver, get_resolver


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class GetResolverOptimizationTests(SimpleTestCase):
    """
    Test that get_resolver returns the same cached URLResolver instance
    when called with None and settings.ROOT_URLCONF.
    """

    def setUp(self):
        # Clear caches before each test
        clear_url_caches()

    def test_get_resolver_with_none_and_root_urlconf_returns_same_instance(self):
        """
        Test that calling get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        returns the same cached URLResolver instance, preventing duplicate _populate() calls.
        """
        # Call with None (should default to settings.ROOT_URLCONF internally)
        resolver_none = get_resolver(None)

        # Call with explicit settings.ROOT_URLCONF
        resolver_explicit = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object (same id)
        self.assertIs(
            resolver_none,
            resolver_explicit,
            "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) should "
            "return the same cached instance"
        )

    def test_get_resolver_caches_correctly(self):
        """
        Test that get_resolver properly caches URLResolver instances.
        """
        # First call
        resolver1 = get_resolver(settings.ROOT_URLCONF)

        # Second call with same argument
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Should return the same cached instance
        self.assertIs(resolver1, resolver2)

    def test_get_resolver_with_different_urlconf_returns_different_instance(self):
        """
        Test that get_resolver returns different instances for different urlconfs.
        """
        # Get resolver for default urlconf
        resolver1 = get_resolver(settings.ROOT_URLCONF)

        # Get resolver for different urlconf
        resolver2 = get_resolver('urlpatterns_reverse.namespace_urls')

        # Should be different instances
        self.assertIsNot(resolver1, resolver2)

    def test_cached_resolver_function_uses_lru_cache(self):
        """
        Test that _get_cached_resolver uses lru_cache correctly.
        """
        # Clear cache
        clear_url_caches()

        # Get cache info
        cache_info_before = _get_cached_resolver.cache_info()
        initial_hits = cache_info_before.hits
        initial_misses = cache_info_before.misses

        # First call - should be a cache miss
        get_resolver(settings.ROOT_URLCONF)
        cache_info_after_first = _get_cached_resolver.cache_info()
        self.assertEqual(cache_info_after_first.misses, initial_misses + 1)

        # Second call - should be a cache hit
        get_resolver(settings.ROOT_URLCONF)
        cache_info_after_second = _get_cached_resolver.cache_info()
        self.assertEqual(cache_info_after_second.hits, initial_hits + 1)

    def test_clear_url_caches_clears_resolver_cache(self):
        """
        Test that clear_url_caches properly clears the resolver cache.
        """
        # Get a resolver to populate cache
        resolver1 = get_resolver(settings.ROOT_URLCONF)

        # Clear caches
        clear_url_caches()

        # Get resolver again - should be a new instance after cache clear
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Should be different instances after cache clear
        self.assertIsNot(resolver1, resolver2)

    def test_get_resolver_none_parameter_normalizes_to_root_urlconf(self):
        """
        Test that get_resolver(None) normalizes to settings.ROOT_URLCONF
        before caching, ensuring the same cache key is used.
        """
        # Clear cache
        clear_url_caches()

        # Call with None
        get_resolver(None)

        # Call with explicit ROOT_URLCONF
        get_resolver(settings.ROOT_URLCONF)

        # Check cache info - should show only 1 miss and 1 hit
        # (first call is miss, second call is hit)
        cache_info = _get_cached_resolver.cache_info()
        self.assertEqual(cache_info.misses, 1,
                        "Should have exactly 1 cache miss")
        self.assertEqual(cache_info.hits, 1,
                        "Should have exactly 1 cache hit")

    def test_populate_called_once_for_none_and_root_urlconf(self):
        """
        Test that URLResolver._populate is only called once when get_resolver
        is called with both None and settings.ROOT_URLCONF.
        This is the key optimization: preventing duplicate expensive _populate calls.
        """
        # Clear cache to start fresh
        clear_url_caches()

        # Patch URLResolver._populate to track calls
        with patch('django.urls.resolvers.URLResolver._populate') as mock_populate:
            # Call get_resolver with None (typical at import time)
            resolver1 = get_resolver(None)
            populate_calls_after_none = mock_populate.call_count

            # Call get_resolver with settings.ROOT_URLCONF (typical after request)
            resolver2 = get_resolver(settings.ROOT_URLCONF)
            populate_calls_after_explicit = mock_populate.call_count

            # _populate should only be called once, not twice
            # (It gets called when we access url_patterns or other properties)
            # Since we're using the same cached resolver, subsequent calls don't create new instances
            self.assertEqual(
                populate_calls_after_none,
                populate_calls_after_explicit,
                "_populate should not be called again when using cached resolver"
            )

            # Verify both calls returned the same resolver instance
            self.assertIs(resolver1, resolver2)
