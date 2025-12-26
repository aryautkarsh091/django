"""
Tests for URLResolver caching optimization.
"""
from django.conf import settings
from django.test import SimpleTestCase
from django.urls import clear_url_caches, get_resolver


class URLResolverCachingTests(SimpleTestCase):
    """
    Tests to ensure that get_resolver() returns the same cached instance
    regardless of whether it's called with None or settings.ROOT_URLCONF.

    This prevents duplicate URLResolver instances from being created and
    prevents expensive URLResolver._populate() from being called multiple times.
    """

    def setUp(self):
        # Clear the cache before each test
        clear_url_caches()

    def test_get_resolver_with_none_and_root_urlconf_returns_same_instance(self):
        """
        Calling get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        should return the exact same cached URLResolver instance.
        """
        # Call get_resolver with None (mimics calls at import time)
        resolver_none = get_resolver(None)

        # Call get_resolver with settings.ROOT_URLCONF (mimics calls after set_urlconf)
        resolver_root = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object (identity check, not equality)
        self.assertIs(
            resolver_none,
            resolver_root,
            "get_resolver(None) and get_resolver(settings.ROOT_URLCONF) should "
            "return the same cached instance to avoid duplicate URLResolver "
            "construction and _populate() calls."
        )

    def test_get_resolver_default_parameter_returns_same_instance(self):
        """
        Calling get_resolver() with no arguments should return the same
        cached instance as get_resolver(settings.ROOT_URLCONF).
        """
        # Call get_resolver with no arguments
        resolver_default = get_resolver()

        # Call get_resolver with explicit ROOT_URLCONF
        resolver_root = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same object
        self.assertIs(
            resolver_default,
            resolver_root,
            "get_resolver() and get_resolver(settings.ROOT_URLCONF) should "
            "return the same cached instance."
        )

    def test_get_resolver_with_different_urlconf_returns_different_instance(self):
        """
        Calling get_resolver with different urlconf values should return
        different URLResolver instances.
        """
        # Get resolver with default ROOT_URLCONF
        resolver_default = get_resolver()

        # Get resolver with a different urlconf
        # Use a module path that exists but is different
        resolver_custom = get_resolver('tests.urlpatterns.path_urls')

        # They should be different objects
        self.assertIsNot(
            resolver_default,
            resolver_custom,
            "get_resolver() with different urlconf values should return "
            "different URLResolver instances."
        )

    def test_populate_called_once_for_cached_resolver(self):
        """
        Verify that _populate is only called once for a cached resolver,
        even when accessed multiple times with different parameter forms (None vs explicit).
        """
        # Get a resolver and trigger _populate by accessing reverse_dict
        resolver1 = get_resolver(None)
        _ = resolver1.reverse_dict  # This triggers _populate()

        # Get resolver again with explicit ROOT_URLCONF
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Should be the same instance
        self.assertIs(resolver1, resolver2)

        # Both should show as populated
        self.assertTrue(resolver1._populated)
        self.assertTrue(resolver2._populated)

        # The _reverse_dict should be the same object (not just equal)
        self.assertIs(resolver1._reverse_dict, resolver2._reverse_dict)
