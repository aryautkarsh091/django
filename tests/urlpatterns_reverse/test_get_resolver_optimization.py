"""
Tests for get_resolver optimization to prevent duplicate URLResolver instances.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches
from django.urls.resolvers import _get_cached_resolver, get_resolver


class GetResolverOptimizationTests(SimpleTestCase):
    """
    Test that get_resolver() doesn't create multiple URLResolver instances
    when called with None and then with settings.ROOT_URLCONF.
    """

    def setUp(self):
        # Clear any cached resolvers before each test
        clear_url_caches()

    def tearDown(self):
        # Clean up after each test
        clear_url_caches()

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_normalizes_none_to_root_urlconf(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached URLResolver instance.
        """
        # Call with None first (as would happen at import time)
        resolver1 = get_resolver(None)

        # Call with explicit ROOT_URLCONF (as happens after set_urlconf)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object (not just equal)
        self.assertIs(resolver1, resolver2,
                      "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) "
                      "should return the same cached instance")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_cache_hit_with_none(self):
        """
        Test that calling get_resolver() multiple times with None
        returns the same cached instance.
        """
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(None)

        self.assertIs(resolver1, resolver2,
                      "Multiple calls to get_resolver(None) should return the same instance")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_cache_hit_with_explicit_urlconf(self):
        """
        Test that calling get_resolver() multiple times with explicit urlconf
        returns the same cached instance.
        """
        resolver1 = get_resolver(settings.ROOT_URLCONF)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        self.assertIs(resolver1, resolver2,
                      "Multiple calls with explicit ROOT_URLCONF should return the same instance")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_cached_resolver_function_is_called_once(self):
        """
        Test that the internal _get_cached_resolver is only called once
        for the same urlconf, regardless of whether get_resolver is called
        with None or the actual urlconf value.
        """
        # Clear cache to start fresh
        clear_url_caches()

        # Get cache info before any calls
        cache_info_before = _get_cached_resolver.cache_info()

        # Call with None
        get_resolver(None)
        cache_info_after_first = _get_cached_resolver.cache_info()

        # Should have 1 miss (first call creates the resolver)
        self.assertEqual(cache_info_after_first.misses - cache_info_before.misses, 1)
        self.assertEqual(cache_info_after_first.hits - cache_info_before.hits, 0)

        # Call with explicit ROOT_URLCONF
        get_resolver(settings.ROOT_URLCONF)
        cache_info_after_second = _get_cached_resolver.cache_info()

        # Should have 1 hit (second call uses cached resolver)
        self.assertEqual(cache_info_after_second.misses - cache_info_after_first.misses, 0)
        self.assertEqual(cache_info_after_second.hits - cache_info_after_first.hits, 1)

        # Call with None again
        get_resolver(None)
        cache_info_after_third = _get_cached_resolver.cache_info()

        # Should have another hit
        self.assertEqual(cache_info_after_third.misses - cache_info_after_second.misses, 0)
        self.assertEqual(cache_info_after_third.hits - cache_info_after_second.hits, 1)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_different_urlconf_creates_different_resolver(self):
        """
        Test that calling get_resolver with a different urlconf
        creates a separate cached instance.
        """
        resolver1 = get_resolver(settings.ROOT_URLCONF)
        resolver2 = get_resolver('urlpatterns_reverse.extra_urls')

        self.assertIsNot(resolver1, resolver2,
                         "Different urlconfs should create different resolver instances")
