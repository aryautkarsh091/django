from django.conf import settings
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


class GetResolverTests(SimpleTestCase):
    """
    Tests for get_resolver optimization to prevent multiple URLResolver instances.
    """

    def setUp(self):
        # Clear the cache before each test
        clear_url_caches()

    def tearDown(self):
        # Clear the cache after each test
        clear_url_caches()

    def test_get_resolver_returns_same_instance_with_none_and_settings(self):
        """
        Test that get_resolver(None) and get_resolver(settings.ROOT_URLCONF)
        return the same cached instance.
        """
        # Get resolver with None (should default to settings.ROOT_URLCONF)
        resolver_none = get_resolver(None)

        # Get resolver with explicit settings.ROOT_URLCONF
        resolver_explicit = get_resolver(settings.ROOT_URLCONF)

        # They should be the exact same instance (same object id)
        self.assertIs(resolver_none, resolver_explicit)

    def test_get_resolver_caches_with_none_parameter(self):
        """
        Test that get_resolver(None) is properly cached and returns
        the same instance on subsequent calls.
        """
        resolver1 = get_resolver(None)
        resolver2 = get_resolver(None)

        # Should be the same cached instance
        self.assertIs(resolver1, resolver2)

    def test_get_resolver_caches_with_explicit_urlconf(self):
        """
        Test that get_resolver(settings.ROOT_URLCONF) is properly cached.
        """
        resolver1 = get_resolver(settings.ROOT_URLCONF)
        resolver2 = get_resolver(settings.ROOT_URLCONF)

        # Should be the same cached instance
        self.assertIs(resolver1, resolver2)

    @override_settings(ROOT_URLCONF='urlpatterns_reverse.urls')
    def test_get_resolver_different_urlconf_different_instance(self):
        """
        Test that different urlconf values result in different resolver instances.
        """
        clear_url_caches()

        resolver1 = get_resolver('urlpatterns_reverse.urls')
        resolver2 = get_resolver('urlpatterns_reverse.namespace_urls')

        # Should be different instances
        self.assertIsNot(resolver1, resolver2)

    def test_get_resolver_prevents_duplicate_population(self):
        """
        Test that calling get_resolver before and after set_urlconf doesn't
        result in duplicate URLResolver instances. This tests the exact issue
        described in the ticket: if reverse() or other code calls get_resolver
        at import time (with None) and then again after request handling
        (with settings.ROOT_URLCONF), it should use the same cached instance.
        """
        from django.urls import set_urlconf

        # Simulate calling get_resolver at import time (before set_urlconf)
        # This would happen if reverse() is called at module level
        resolver_before = get_resolver(None)

        # Simulate what happens during request handling
        # BaseHandler.get_response calls set_urlconf(settings.ROOT_URLCONF)
        set_urlconf(settings.ROOT_URLCONF)

        # Now get_resolver is called again with the explicit ROOT_URLCONF
        # This would happen in request processing
        resolver_after = get_resolver(settings.ROOT_URLCONF)

        # They should be the same instance - no duplicate URLResolver created
        self.assertIs(resolver_before, resolver_after)

        # Clean up: reset urlconf
        set_urlconf(None)
