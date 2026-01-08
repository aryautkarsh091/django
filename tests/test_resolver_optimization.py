"""
Test to verify that get_resolver() optimization prevents multiple URLResolver
instances from being created when called with None before set_urlconf is called.
"""
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import get_resolver
from django.urls.base import clear_url_caches
from django.urls.resolvers import URLResolver


class GetResolverOptimizationTests(SimpleTestCase):
    """
    Tests for the get_resolver optimization that normalizes urlconf=None
    to settings.ROOT_URLCONF before caching.
    """

    def tearDown(self):
        """Clear URL caches after each test."""
        clear_url_caches()

    def test_get_resolver_caching_with_none(self):
        """
        get_resolver(None) and get_resolver(ROOT_URLCONF) return the same
        cached URLResolver instance after normalization.
        """
        # First call with None (simulating import-time call)
        resolver_none = get_resolver(None)

        # Second call with None should return the same instance
        resolver_none_2 = get_resolver(None)
        self.assertIs(resolver_none, resolver_none_2,
                      "Same None calls should return same instance")

        # Third call with the actual ROOT_URLCONF should return the same instance
        resolver_explicit = get_resolver(settings.ROOT_URLCONF)
        self.assertIs(resolver_none, resolver_explicit,
                      "None and ROOT_URLCONF should return the same cached instance "
                      "after normalization")

    def test_get_resolver_no_default(self):
        """
        get_resolver() without arguments returns the same instance as
        get_resolver(ROOT_URLCONF).
        """
        # Call without arguments (uses default None)
        resolver_default = get_resolver()

        # Call with explicit ROOT_URLCONF
        resolver_explicit = get_resolver(settings.ROOT_URLCONF)

        self.assertIs(resolver_default, resolver_explicit,
                      "Default and explicit ROOT_URLCONF should return same instance")

    def test_urlresolver_populate_called_once(self):
        """
        URLResolver._populate() is called only once for the same URLResolver
        across multiple get_resolver() calls.
        """
        populate_call_count = 0
        original_populate = URLResolver._populate

        def tracked_populate(self):
            nonlocal populate_call_count
            populate_call_count += 1
            return original_populate(self)

        with patch.object(URLResolver, '_populate', tracked_populate):
            # First call with None
            resolver1 = get_resolver(None)
            initial_count = populate_call_count

            # Second call with ROOT_URLCONF (should not trigger another _populate)
            resolver2 = get_resolver(settings.ROOT_URLCONF)
            final_count = populate_call_count

            # They should be the same instance and _populate should be called only once
            self.assertIs(resolver1, resolver2,
                          "Should return same instance")
            self.assertEqual(final_count, initial_count,
                             f"_populate() should not be called again. "
                             f"Initial: {initial_count}, Final: {final_count}")

    def test_get_resolver_with_explicit_urlconf(self):
        """
        get_resolver() with an explicit urlconf argument creates a different
        resolver instance (as expected).
        """
        # Get resolver with default ROOT_URLCONF
        resolver_default = get_resolver()

        # Import a different urlconf module
        from urlpatterns_reverse import named_urls

        # Get resolver with a different urlconf
        resolver_other = get_resolver(named_urls)

        # They should be different instances
        self.assertIsNot(resolver_default, resolver_other,
                         "Different urlconfs should create different resolver instances")
