"""
Performance tests to demonstrate URLResolver caching optimization.
"""
import time
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import clear_url_caches, get_resolver


class URLResolverOptimizationTests(SimpleTestCase):
    """
    Tests demonstrating the performance improvement from the optimization
    that prevents duplicate URLResolver instances from being created.
    """

    def setUp(self):
        clear_url_caches()

    def test_populate_only_called_once(self):
        """
        URLResolver._populate should only be called once even when get_resolver
        is called with both None and settings.ROOT_URLCONF.
        """
        # Get the resolver with None
        resolver1 = get_resolver(None)

        # Mock the _populate method to track if it gets called
        original_populate = resolver1._populate
        call_count = {'count': 0}

        def counting_populate():
            call_count['count'] += 1
            return original_populate()

        resolver1._populate = counting_populate

        # First access to reverse_dict should trigger populate
        _ = resolver1.reverse_dict
        first_call_count = call_count['count']

        # Get resolver with explicit ROOT_URLCONF - should be same instance
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Verify it's the same instance
        self.assertIs(resolver1, resolver2)

        # Access reverse_dict again
        _ = resolver2.reverse_dict

        # _populate should not have been called again
        self.assertEqual(
            call_count['count'],
            first_call_count,
            "_populate should only be called once for the cached resolver instance"
        )

    def test_same_urlconf_module_instance(self):
        """
        The urlconf_module should be the same instance when using cached resolvers.
        """
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Access the cached property
        module1 = resolver1.urlconf_module
        module2 = resolver2.urlconf_module

        # Should be the exact same module instance
        self.assertIs(module1, module2)

    def test_reverse_dict_shared_between_calls(self):
        """
        The reverse_dict should be shared between calls with None and ROOT_URLCONF.
        """
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Trigger population
        dict1 = resolver1.reverse_dict
        dict2 = resolver2.reverse_dict

        # Should be the exact same dict instance, not just equal
        self.assertIs(resolver1._reverse_dict, resolver2._reverse_dict)
        self.assertIs(dict1, dict2)

    def test_optimization_vs_naive_implementation(self):
        """
        Demonstrate that the optimization reduces resolver construction time.
        This test shows that calling get_resolver multiple times with different
        parameter forms (None vs explicit) doesn't cause duplicate resolver creation.
        """
        clear_url_caches()

        # Call with different forms and verify they're all the same instance
        r1 = get_resolver(None)
        r2 = get_resolver(settings.ROOT_URLCONF)
        r3 = get_resolver(None)
        r4 = get_resolver(settings.ROOT_URLCONF)

        # All should be the same instance
        self.assertIs(r1, r2, "get_resolver(None) and get_resolver(ROOT_URLCONF) should return same instance")
        self.assertIs(r2, r3, "Repeated calls should return same cached instance")
        self.assertIs(r3, r4, "Repeated calls should return same cached instance")

        # They should all share the same identity
        resolver_ids = {id(r1), id(r2), id(r3), id(r4)}
        self.assertEqual(len(resolver_ids), 1,
            "All resolver calls with equivalent urlconf values should return "
            "the exact same cached URLResolver instance")
