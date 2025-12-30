"""
Tests for get_resolver optimization to ensure only one URLResolver is created.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import get_resolver
from django.urls.base import set_urlconf, get_urlconf
from django.urls.resolvers import _get_resolver


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class GetResolverOptimizationTests(SimpleTestCase):
    """
    Test that get_resolver doesn't create multiple URLResolver instances
    when called with None vs settings.ROOT_URLCONF.
    """

    def setUp(self):
        """Clear caches before each test."""
        _get_resolver.cache_clear()
        set_urlconf(None)

    def test_get_resolver_with_none_and_root_urlconf_returns_same_instance(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached instance.

        This is important because:
        - Before request handling: get_urlconf() returns None
        - After request handling: get_urlconf() returns settings.ROOT_URLCONF

        If they create different instances, URLResolver._populate() is called
        twice, which is expensive for applications with many routes.
        """
        # Simulate pre-request state: get_urlconf() returns None
        resolver_with_none = get_resolver(None)

        # Simulate post-request state: get_urlconf() returns settings.ROOT_URLCONF
        set_urlconf(settings.ROOT_URLCONF)
        resolver_with_root_urlconf = get_resolver(settings.ROOT_URLCONF)

        # They should be the same instance due to caching
        self.assertIs(
            resolver_with_none,
            resolver_with_root_urlconf,
            "get_resolver should return the same instance for None and "
            "settings.ROOT_URLCONF to avoid multiple expensive _populate() calls"
        )

        # Verify cache info shows only one miss (first call)
        cache_info = _get_resolver.cache_info()
        self.assertEqual(cache_info.misses, 1,
                        "Should only have one cache miss (one resolver created)")
        self.assertEqual(cache_info.hits, 1,
                        "Should have one cache hit (second call reused cache)")

    def test_get_resolver_normalizes_none_before_caching(self):
        """
        Test that get_resolver normalizes None to settings.ROOT_URLCONF
        before checking the cache.
        """
        # First call with None
        resolver1 = get_resolver(None)

        # Second call with explicit ROOT_URLCONF
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Should be the same instance
        self.assertIs(resolver1, resolver2)

        # Cache should show only one resolver was created
        cache_info = _get_resolver.cache_info()
        self.assertEqual(cache_info.misses, 1)
        self.assertEqual(cache_info.hits, 1)

    def test_get_resolver_with_different_urlconf_creates_new_instance(self):
        """
        Test that get_resolver creates different instances for different
        URLconf modules.
        """
        resolver1 = get_resolver('urlpatterns_reverse.urls')
        resolver2 = get_resolver('urlpatterns_reverse.namespace_urls')

        # These should be different instances
        self.assertIsNot(resolver1, resolver2)

        # Cache should show two misses (two different resolvers created)
        cache_info = _get_resolver.cache_info()
        self.assertEqual(cache_info.misses, 2)

    def test_reverse_before_and_after_set_urlconf_uses_same_resolver(self):
        """
        Test the real-world scenario described in the issue:
        - reverse() is called at import time (before set_urlconf)
        - Later, a request is handled and set_urlconf is called
        - reverse() is called again

        Both reverse() calls should use the same cached URLResolver.
        """
        from django.urls import reverse

        # Simulate import-time reverse call (before set_urlconf)
        # At this point, get_urlconf() returns None
        set_urlconf(None)
        try:
            reverse('normal-view', kwargs={'arg1': '1', 'arg2': '2'})
        except Exception:
            pass  # We don't care if reverse fails, just that it creates a resolver

        cache_info_after_first = _get_resolver.cache_info()
        first_misses = cache_info_after_first.misses

        # Simulate request handling: set_urlconf is called
        set_urlconf(settings.ROOT_URLCONF)

        # Simulate another reverse call after request handling
        try:
            reverse('normal-view', kwargs={'arg1': '1', 'arg2': '2'})
        except Exception:
            pass

        cache_info_after_second = _get_resolver.cache_info()
        second_misses = cache_info_after_second.misses

        # Both calls should use the same cached resolver (no new misses)
        self.assertEqual(
            first_misses,
            second_misses,
            "reverse() should use the same cached URLResolver before and after "
            "set_urlconf() to avoid multiple expensive _populate() calls"
        )
