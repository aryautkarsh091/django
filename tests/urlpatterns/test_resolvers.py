from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches
from django.urls.resolvers import RegexPattern, RoutePattern, get_resolver
from django.utils.translation import gettext_lazy as _


class RegexPatternTests(SimpleTestCase):

    def test_str(self):
        self.assertEqual(str(RegexPattern(_('^translated/$'))), '^translated/$')


class RoutePatternTests(SimpleTestCase):

    def test_str(self):
        self.assertEqual(str(RoutePattern(_('translated/'))), 'translated/')


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class GetResolverOptimizationTests(SimpleTestCase):
    """
    Tests for the optimization that prevents multiple URLResolver instances
    from being created when get_resolver() is called with None and then with
    settings.ROOT_URLCONF.
    """

    def setUp(self):
        """Clear URL caches before each test."""
        clear_url_caches()

    def tearDown(self):
        """Clear URL caches after each test."""
        clear_url_caches()

    def test_get_resolver_with_none_uses_settings(self):
        """
        Test that calling get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached instance.
        """
        from django.conf import settings

        # Call with None first (simulates call before request handling)
        resolver1 = get_resolver(None)

        # Call with settings.ROOT_URLCONF (simulates call after request handling)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object due to caching
        self.assertIs(resolver1, resolver2,
                     "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) "
                     "should return the same cached instance")

    def test_get_resolver_with_explicit_urlconf(self):
        """
        Test that calling get_resolver with an explicit urlconf creates a
        separate cached instance.
        """
        from django.conf import settings

        # Get resolver with default urlconf
        default_resolver = get_resolver(None)

        # Get resolver with explicit different urlconf
        custom_resolver = get_resolver('urlpatterns_reverse.included_urls')

        # They should be different instances
        self.assertIsNot(default_resolver, custom_resolver,
                        "get_resolver() should create different instances for "
                        "different urlconfs")

        # But calling again with the same explicit urlconf should return cached
        custom_resolver2 = get_resolver('urlpatterns_reverse.included_urls')
        self.assertIs(custom_resolver, custom_resolver2,
                     "get_resolver() should cache instances by urlconf")

    def test_get_resolver_caching_order_independence(self):
        """
        Test that the order of calling get_resolver(None) vs
        get_resolver(settings.ROOT_URLCONF) doesn't matter.
        """
        from django.conf import settings

        # First scenario: call with settings.ROOT_URLCONF first
        clear_url_caches()
        resolver1 = get_resolver(settings.ROOT_URLCONF)
        resolver2 = get_resolver(None)
        self.assertIs(resolver1, resolver2)

        # Second scenario: call with None first
        clear_url_caches()
        resolver3 = get_resolver(None)
        resolver4 = get_resolver(settings.ROOT_URLCONF)
        self.assertIs(resolver3, resolver4)

    def test_get_resolver_no_duplicate_instances(self):
        """
        Test that only one URLResolver instance is created when get_resolver
        is called with both None and settings.ROOT_URLCONF.

        This verifies the optimization prevents creating multiple resolver
        instances with duplicate _populate calls.
        """
        from django.conf import settings
        from django.urls.resolvers import _get_cached_resolver

        # Clear cache to start fresh
        clear_url_caches()

        # Track the number of URLResolver instances created
        cache_info_before = _get_cached_resolver.cache_info()

        # Call get_resolver with None (simulates call at import time)
        resolver1 = get_resolver(None)
        cache_info_after_first = _get_cached_resolver.cache_info()

        # Call get_resolver with settings.ROOT_URLCONF (simulates call after request handling)
        resolver2 = get_resolver(settings.ROOT_URLCONF)
        cache_info_after_second = _get_cached_resolver.cache_info()

        # Verify that only one instance was created (one cache miss)
        cache_misses_first_call = cache_info_after_first.misses - cache_info_before.misses
        cache_misses_second_call = cache_info_after_second.misses - cache_info_after_first.misses

        self.assertEqual(cache_misses_first_call, 1,
                        "First call should create exactly one resolver instance")
        self.assertEqual(cache_misses_second_call, 0,
                        "Second call should reuse the cached instance (no new resolver created)")
        self.assertIs(resolver1, resolver2,
                     "Both calls should return the same cached resolver instance")
