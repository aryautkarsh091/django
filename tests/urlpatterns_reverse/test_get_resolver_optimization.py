"""
Test for the get_resolver optimization that ensures calling get_resolver()
with None and with settings.ROOT_URLCONF returns the same cached instance.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver


class GetResolverOptimizationTests(SimpleTestCase):
    """
    Tests to ensure get_resolver() doesn't create multiple URLResolver instances
    when called with None vs settings.ROOT_URLCONF.
    """

    def setUp(self):
        # Clear caches before each test
        clear_url_caches()

    def tearDown(self):
        # Clear caches after each test
        clear_url_caches()

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_with_none_and_root_urlconf_returns_same_instance(self):
        """
        Calling get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        should return the same cached URLResolver instance.
        """
        # Clear the cache to start fresh
        clear_url_caches()

        # First call with None (simulates call before request handling)
        resolver1 = get_resolver(None)

        # Second call with settings.ROOT_URLCONF (simulates call during request)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object
        self.assertIs(resolver1, resolver2)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_caching_reduces_populate_calls(self):
        """
        Verify that get_resolver properly caches instances to avoid
        multiple expensive _populate() calls.
        """
        clear_url_caches()

        # First call creates and caches the resolver
        resolver1 = get_resolver(None)
        # Trigger _populate by accessing reverse_dict
        _ = resolver1.reverse_dict

        # Second call should return the same cached instance
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # They should be the same instance
        self.assertIs(resolver1, resolver2)

        # Both should have the same _populated state
        self.assertTrue(resolver1._populated)
        self.assertTrue(resolver2._populated)
