from django.conf import settings
from django.test import SimpleTestCase
from django.urls import clear_url_caches, get_resolver
from django.urls.resolvers import RegexPattern, RoutePattern
from django.utils.translation import gettext_lazy as _


class RegexPatternTests(SimpleTestCase):

    def test_str(self):
        self.assertEqual(str(RegexPattern(_('^translated/$'))), '^translated/$')


class RoutePatternTests(SimpleTestCase):

    def test_str(self):
        self.assertEqual(str(RoutePattern(_('translated/'))), 'translated/')


class GetResolverCachingTests(SimpleTestCase):
    """
    Tests to verify that get_resolver properly caches URLResolvers
    to avoid expensive multiple calls to URLResolver._populate().
    """

    def test_get_resolver_with_none_and_root_urlconf_returns_same_instance(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached URLResolver instance.

        This is an optimization to prevent multiple expensive URLResolver._populate()
        calls when get_resolver is called before and after set_urlconf is called
        during request handling.
        """
        # Clear the cache to ensure we're starting fresh
        clear_url_caches()

        # Get resolver with None (as would happen before set_urlconf is called)
        resolver_none = get_resolver(None)

        # Get resolver with explicit ROOT_URLCONF (as would happen after set_urlconf)
        resolver_explicit = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object (same id)
        self.assertIs(resolver_none, resolver_explicit,
                      "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) "
                      "should return the same cached URLResolver instance")

    def test_get_resolver_with_different_urlconf_returns_different_instances(self):
        """
        Test that get_resolver with different urlconf parameters returns
        different URLResolver instances.
        """
        clear_url_caches()

        # Get resolver with ROOT_URLCONF
        resolver_root = get_resolver(settings.ROOT_URLCONF)

        # Get resolver with a different urlconf
        resolver_different = get_resolver('urlpatterns.path_urls')

        # They should be different objects
        self.assertIsNot(resolver_root, resolver_different,
                         "get_resolver with different urlconf should return "
                         "different URLResolver instances")

    def test_get_resolver_caching_uses_internal_cache(self):
        """
        Test that the internal caching mechanism (_get_resolver_impl)
        is working correctly.
        """
        from django.urls.resolvers import _get_resolver_impl

        clear_url_caches()

        # Check initial cache state
        initial_cache_info = _get_resolver_impl.cache_info()

        # First call should create a new entry
        get_resolver(None)
        after_first_call = _get_resolver_impl.cache_info()
        self.assertEqual(after_first_call.misses, initial_cache_info.misses + 1,
                         "First call should result in a cache miss")

        # Second call with None should hit the cache
        get_resolver(None)
        after_second_call = _get_resolver_impl.cache_info()
        self.assertEqual(after_second_call.hits, after_first_call.hits + 1,
                         "Second call with None should hit the cache")

        # Third call with explicit ROOT_URLCONF should also hit the cache
        # (because None is normalized to ROOT_URLCONF before caching)
        get_resolver(settings.ROOT_URLCONF)
        after_third_call = _get_resolver_impl.cache_info()
        self.assertEqual(after_third_call.hits, after_second_call.hits + 1,
                         "Call with explicit ROOT_URLCONF should hit the cache "
                         "created by the None call")
