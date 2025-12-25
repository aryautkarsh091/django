"""
Additional tests demonstrating the resolver optimization benefits.
"""
from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver
from django.urls.resolvers import URLResolver


@override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
class ResolverOptimizationBenefitsTests(SimpleTestCase):
    """
    Tests demonstrating the benefits of the get_resolver optimization.

    These tests verify that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
    return the same cached URLResolver instance, which prevents:
    1. Duplicate URLResolver instantiation
    2. Multiple expensive _populate() calls
    3. Duplicate memory usage for resolver caches
    """

    def test_populate_called_once_for_root_resolver(self):
        """
        Test that _populate is only called once for the root resolver instance,
        even when get_resolver is called with both None and settings.ROOT_URLCONF.
        """
        clear_url_caches()

        # Track _populate calls for the root resolver specifically
        root_resolver_populate_count = 0
        original_populate = URLResolver._populate

        def tracking_populate(self):
            nonlocal root_resolver_populate_count
            # Only count populate calls for the root resolver (pattern is r'^/')
            if str(self.pattern) == '^/':
                root_resolver_populate_count += 1
            return original_populate(self)

        URLResolver._populate = tracking_populate

        try:
            # Get resolver with None (simulating import-time call)
            resolver1 = get_resolver(None)
            # Force population by accessing reverse_dict
            _ = resolver1.reverse_dict

            populate_after_first_call = root_resolver_populate_count

            # Get resolver with settings.ROOT_URLCONF (simulating request-time call)
            resolver2 = get_resolver(settings.ROOT_URLCONF)
            # Try to access reverse_dict again
            _ = resolver2.reverse_dict

            populate_after_second_call = root_resolver_populate_count

            # Both should be the same instance
            self.assertIs(resolver1, resolver2)

            # Root resolver's _populate should have been called during first access
            self.assertGreater(
                populate_after_first_call, 0,
                "Root resolver should be populated on first access"
            )

            # Root resolver's _populate should NOT be called again for the second access
            # since it's the same cached instance
            self.assertEqual(
                populate_after_first_call, populate_after_second_call,
                "Root resolver should not be populated again when accessing "
                "the same cached instance"
            )
        finally:
            URLResolver._populate = original_populate

    def test_memory_efficiency(self):
        """
        Test that we only store one resolver instance in memory,
        not multiple copies.
        """
        clear_url_caches()

        # Get resolvers through different code paths
        resolver_none = get_resolver(None)
        resolver_settings = get_resolver(settings.ROOT_URLCONF)
        resolver_none_again = get_resolver(None)

        # All should be the exact same object in memory
        self.assertIs(resolver_none, resolver_settings)
        self.assertIs(resolver_settings, resolver_none_again)

        # Verify they all have the same internal cache objects
        self.assertIs(resolver_none._reverse_dict, resolver_settings._reverse_dict)
        self.assertIs(resolver_none._namespace_dict, resolver_settings._namespace_dict)
        self.assertIs(resolver_none._app_dict, resolver_settings._app_dict)

    def test_optimization_with_different_urlconfs(self):
        """
        Test that different urlconfs still get different resolver instances,
        but same urlconf always returns same instance.
        """
        clear_url_caches()

        # Same urlconf should return same instance
        resolver1 = get_resolver('urlpatterns_reverse.urls')
        resolver2 = get_resolver('urlpatterns_reverse.urls')
        self.assertIs(resolver1, resolver2)

        # Different urlconf should return different instance
        resolver3 = get_resolver('urlpatterns_reverse.namespace_urls')
        self.assertIsNot(resolver1, resolver3)

        # But same different urlconf should be cached
        resolver4 = get_resolver('urlpatterns_reverse.namespace_urls')
        self.assertIs(resolver3, resolver4)
