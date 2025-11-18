"""
Integration tests to verify get_resolver optimization works with actual request flow.
"""
from unittest.mock import Mock, patch

from django.conf import settings
from django.core.handlers.base import BaseHandler
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver
from django.urls.resolvers import _get_cached_resolver


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class RequestFlowIntegrationTests(SimpleTestCase):
    """
    Test that get_resolver optimization works correctly in the actual
    request handling flow, where set_urlconf is called.
    """

    def setUp(self):
        # Clear caches before each test
        clear_url_caches()
        self.factory = RequestFactory()

    def test_resolver_instance_reused_across_request_handling(self):
        """
        Test that the same URLResolver instance is used when get_resolver
        is called before and after request handling.
        """
        # Simulate calling get_resolver at import time (before any request)
        # This is what happens when reverse() is called at module level
        resolver_before_request = get_resolver(None)

        # Simulate what happens during request handling
        handler = BaseHandler()
        request = self.factory.get('/normal/42/37/')

        # During request handling, set_urlconf is called with settings.ROOT_URLCONF
        # Then get_resolver is called
        from django.urls import set_urlconf
        set_urlconf(settings.ROOT_URLCONF)
        resolver_during_request = get_resolver(settings.ROOT_URLCONF)

        # Both should be the exact same cached instance
        self.assertIs(
            resolver_before_request,
            resolver_during_request,
            "Resolver instance should be reused from cache"
        )

    def test_cache_hit_after_first_get_resolver_call(self):
        """
        Test that subsequent get_resolver calls result in cache hits.
        """
        clear_url_caches()

        # Get initial cache info
        initial_cache_info = _get_cached_resolver.cache_info()

        # First call (simulating import time)
        get_resolver(None)
        cache_info_after_first = _get_cached_resolver.cache_info()

        # Should have one more miss than initial
        self.assertEqual(
            cache_info_after_first.misses,
            initial_cache_info.misses + 1
        )

        # Second call (simulating request handling)
        get_resolver(settings.ROOT_URLCONF)
        cache_info_after_second = _get_cached_resolver.cache_info()

        # Should have one more hit than after first call
        self.assertEqual(
            cache_info_after_second.hits,
            cache_info_after_first.hits + 1
        )

        # Misses should remain the same
        self.assertEqual(
            cache_info_after_second.misses,
            cache_info_after_first.misses
        )

    def test_get_resolver_from_reverse_reuses_cache(self):
        """
        Test that calling get_resolver through reverse() reuses
        the cached URLResolver instance properly.
        """
        clear_url_caches()

        # First, get a resolver directly (simulating import time)
        resolver1 = get_resolver(settings.ROOT_URLCONF)

        # Now simulate what happens during a request:
        # set_urlconf is called, then get_resolver is used
        from django.urls import set_urlconf
        set_urlconf(settings.ROOT_URLCONF)

        # Get resolver again (this is what reverse() does internally)
        from django.urls.base import get_urlconf
        urlconf = get_urlconf()  # Should return settings.ROOT_URLCONF
        resolver2 = get_resolver(urlconf)

        # Both resolvers should be the exact same instance
        self.assertIs(resolver1, resolver2,
                     "Resolver instances should be identical")

        # Cache should show 1 miss and 1 hit
        cache_info = _get_cached_resolver.cache_info()
        self.assertEqual(cache_info.misses, 1,
                        "Should have exactly 1 cache miss")
        self.assertEqual(cache_info.hits, 1,
                        "Should have exactly 1 cache hit")
