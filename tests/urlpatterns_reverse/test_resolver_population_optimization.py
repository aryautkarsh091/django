"""
Tests for URLResolver._populate optimization - ensuring it's called only once
even when get_resolver is called before and after set_urlconf.
"""
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, get_resolver
from django.urls.base import set_urlconf
from django.urls.resolvers import URLResolver


class URLResolverPopulateOptimizationTests(SimpleTestCase):
    """
    Test that URLResolver._populate is only called once, not multiple times
    when get_resolver is called with None and then with settings.ROOT_URLCONF.
    """

    def setUp(self):
        # Clear any cached resolvers before each test
        clear_url_caches()

    def tearDown(self):
        # Clean up after each test
        clear_url_caches()

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_populate_called_once_when_using_none_then_root_urlconf(self):
        """
        Simulate the real-world scenario:
        1. reverse() is called at import time (before set_urlconf)
        2. Request handler calls set_urlconf(settings.ROOT_URLCONF)
        3. reverse() is called again during request handling

        URLResolver._populate should only be called once, not twice.
        """
        # Track calls to _populate for the root resolver only
        populate_call_count = 0
        original_populate = URLResolver._populate

        def counting_populate(self):
            nonlocal populate_call_count
            # Only count calls for the root resolver (with pattern ^/)
            if str(self.pattern) == '^/':
                populate_call_count += 1
            return original_populate(self)

        with patch.object(URLResolver, '_populate', counting_populate):
            # Step 1: Call get_resolver at "import time" (with None)
            resolver1 = get_resolver(None)

            # Force population by accessing reverse_dict
            # This simulates calling reverse() at import time
            _ = resolver1.reverse_dict

            # At this point, _populate should have been called once
            self.assertEqual(populate_call_count, 1,
                             "URLResolver._populate should be called once for the first resolver")

            # Step 2: Simulate request handler calling set_urlconf
            set_urlconf(settings.ROOT_URLCONF)

            # Step 3: Call get_resolver during request handling
            resolver2 = get_resolver(settings.ROOT_URLCONF)

            # This should be the same resolver instance (not a new one)
            self.assertIs(resolver1, resolver2,
                          "Should reuse the same resolver instance")

            # Access reverse_dict again (simulates calling reverse during request)
            _ = resolver2.reverse_dict

            # _populate should NOT have been called again
            self.assertEqual(populate_call_count, 1,
                             "URLResolver._populate should still be 1, not called again for the same resolver")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_populate_called_once_when_using_root_urlconf_then_none(self):
        """
        Test the reverse scenario: ROOT_URLCONF first, then None.
        This can happen if set_urlconf is called before any import-time URL resolution.
        """
        populate_call_count = 0
        original_populate = URLResolver._populate

        def counting_populate(self):
            nonlocal populate_call_count
            # Only count calls for the root resolver (with pattern ^/)
            if str(self.pattern) == '^/':
                populate_call_count += 1
            return original_populate(self)

        with patch.object(URLResolver, '_populate', counting_populate):
            # Call with explicit ROOT_URLCONF first
            resolver1 = get_resolver(settings.ROOT_URLCONF)
            _ = resolver1.reverse_dict

            self.assertEqual(populate_call_count, 1,
                             "URLResolver._populate should be called once")

            # Call with None later
            resolver2 = get_resolver(None)
            _ = resolver2.reverse_dict

            # Should be the same resolver, no additional populate call
            self.assertIs(resolver1, resolver2)
            self.assertEqual(populate_call_count, 1,
                             "URLResolver._populate should still be 1")

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_different_urlconf_calls_populate_separately(self):
        """
        Test that using a different urlconf creates a separate resolver
        and calls _populate for that separate resolver.
        """
        populate_call_count = 0
        original_populate = URLResolver._populate

        def counting_populate(self):
            nonlocal populate_call_count
            # Only count calls for the root resolver (with pattern ^/)
            if str(self.pattern) == '^/':
                populate_call_count += 1
            return original_populate(self)

        with patch.object(URLResolver, '_populate', counting_populate):
            # First urlconf
            resolver1 = get_resolver(settings.ROOT_URLCONF)
            _ = resolver1.reverse_dict

            self.assertEqual(populate_call_count, 1)

            # Different urlconf - should create new resolver and call _populate again
            resolver2 = get_resolver('urlpatterns_reverse.extra_urls')
            _ = resolver2.reverse_dict

            self.assertIsNot(resolver1, resolver2)
            self.assertEqual(populate_call_count, 2,
                             "Different urlconf should create new resolver with separate _populate call")
