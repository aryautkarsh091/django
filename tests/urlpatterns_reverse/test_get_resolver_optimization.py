"""
Test for URLResolver caching optimization.

Tests that get_resolver() returns the same URLResolver instance when called
with None and settings.ROOT_URLCONF, preventing duplicate expensive _populate()
calls.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver
from django.urls.base import set_urlconf, get_urlconf


class GetResolverOptimizationTests(SimpleTestCase):
    """
    Test that get_resolver caches properly when called with None vs
    settings.ROOT_URLCONF to avoid duplicate URLResolver._populate calls.
    """

    def tearDown(self):
        # Clean up any thread-local urlconf settings
        set_urlconf(None)
        clear_url_caches()

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_returns_same_instance_for_none_and_root_urlconf(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached instance.
        """
        # Clear caches to start fresh
        clear_url_caches()

        # First call with None (typical at import time)
        resolver1 = get_resolver(None)

        # Second call with explicit ROOT_URLCONF (typical after set_urlconf)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object (not just equal)
        self.assertIs(resolver1, resolver2,
                      "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) "
                      "should return the same cached instance")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_with_get_urlconf_returns_same_instance(self):
        """
        Test that calling get_resolver with get_urlconf() result returns the
        same instance as calling with None before set_urlconf is called.
        """
        # Clear caches and ensure no urlconf is set
        clear_url_caches()
        set_urlconf(None)

        # get_urlconf() returns None when no urlconf is set
        self.assertIsNone(get_urlconf())

        # Get resolver with None (mimics reverse() call at import time)
        resolver1 = get_resolver(None)

        # Get resolver with get_urlconf() result (mimics reverse() call at import time)
        resolver2 = get_resolver(get_urlconf())

        # They should be the same instance
        self.assertIs(resolver1, resolver2)

        # Now simulate request handling by setting urlconf
        set_urlconf(settings.ROOT_URLCONF)

        # Get resolver again (mimics reverse() call during request)
        resolver3 = get_resolver(get_urlconf())

        # Should still be the same instance
        self.assertIs(resolver1, resolver3,
                      "URLResolver instance should be reused after set_urlconf")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_populate_called_once(self):
        """
        Test that URLResolver._populate is only called once even when
        get_resolver is called multiple times with different argument forms.
        """
        # Clear caches to start fresh
        clear_url_caches()

        # Get resolver multiple times with different argument forms
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(settings.ROOT_URLCONF)
        resolver3 = get_resolver(None)

        # All should be the same instance
        self.assertIs(resolver1, resolver2)
        self.assertIs(resolver2, resolver3)

        # _populate is called lazily, so it won't be populated until accessed
        self.assertFalse(resolver1._populated,
                        "URLResolver should not be populated until accessed")

        # Access a property that triggers _populate
        _ = resolver1.reverse_dict

        # Now it should be populated
        self.assertTrue(resolver1._populated,
                       "URLResolver should be populated after accessing reverse_dict")

        # Since all three resolvers are the same instance, they all show as populated
        self.assertTrue(resolver2._populated)
        self.assertTrue(resolver3._populated)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_different_urlconf_creates_different_resolver(self):
        """
        Test that get_resolver creates different instances for different
        urlconf modules.
        """
        # Clear caches to start fresh
        clear_url_caches()

        # Get resolver with default urlconf
        resolver1 = get_resolver(settings.ROOT_URLCONF)

        # Get resolver with a different urlconf
        resolver2 = get_resolver('urlpatterns_reverse.extra_urls')

        # They should be different instances
        self.assertIsNot(resolver1, resolver2,
                        "Different urlconf values should create different resolvers")
