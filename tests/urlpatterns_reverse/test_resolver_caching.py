"""
Tests for URLResolver caching behavior with get_resolver.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver, set_urlconf, get_urlconf


class GetResolverCachingTests(SimpleTestCase):
    """
    Test that get_resolver properly handles caching when urlconf changes.
    """

    def setUp(self):
        # Clear all URL caches before each test
        clear_url_caches()
        # Clear any thread-local urlconf
        set_urlconf(None)

    def tearDown(self):
        # Clean up after each test
        clear_url_caches()
        set_urlconf(None)

    def test_get_resolver_with_none_uses_settings(self):
        """
        When get_resolver is called with None, it should use settings.ROOT_URLCONF.
        """
        resolver = get_resolver(None)
        self.assertEqual(resolver.urlconf_name, settings.ROOT_URLCONF)

    def test_get_resolver_caches_by_urlconf_value_not_none(self):
        """
        get_resolver should cache based on the actual urlconf value, not whether
        None was passed. This prevents creating multiple URLResolver instances
        when set_urlconf is used.

        This test demonstrates the optimization: even when calling get_resolver
        with None before and after set_urlconf, we should get the same cached
        instance if they resolve to the same urlconf value.
        """
        # Get urlconf before set_urlconf is called
        # At this point, get_urlconf() returns None, but get_resolver(None)
        # should resolve to settings.ROOT_URLCONF
        resolver1 = get_resolver(None)

        # Simulate what happens during request handling
        set_urlconf(settings.ROOT_URLCONF)

        # Get resolver again - should be the same cached instance
        # because both None and settings.ROOT_URLCONF should resolve
        # to the same value
        resolver2 = get_resolver(None)

        # These should be the same object due to caching
        self.assertIs(resolver1, resolver2,
                      "get_resolver should return the same cached instance "
                      "when None and settings.ROOT_URLCONF resolve to the same value")

    def test_get_resolver_creates_different_instances_for_different_urlconfs(self):
        """
        get_resolver should create different URLResolver instances for
        actually different urlconf values.
        """
        resolver1 = get_resolver('urlpatterns_reverse.urls')
        resolver2 = get_resolver('urlpatterns_reverse.no_urls')

        self.assertIsNot(resolver1, resolver2,
                         "Different urlconf values should create different resolvers")
        self.assertEqual(resolver1.urlconf_name, 'urlpatterns_reverse.urls')
        self.assertEqual(resolver2.urlconf_name, 'urlpatterns_reverse.no_urls')

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_with_explicit_urlconf_vs_none(self):
        """
        After the fix, get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        should return the same cached instance.
        """
        # Clear cache to start fresh
        clear_url_caches()

        resolver1 = get_resolver(None)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Should be the same cached instance
        self.assertIs(resolver1, resolver2,
                      "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) "
                      "should return the same cached instance")
