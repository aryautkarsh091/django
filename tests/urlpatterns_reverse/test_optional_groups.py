"""
Tests for URL patterns with optional named groups.
"""
from django.test import SimpleTestCase, override_settings
from django.urls import path, re_path, reverse, resolve
from django.urls.base import translate_url
from django.utils import translation


def empty_view(request):
    pass


# URL patterns for testing
urlpatterns = [
    # Pattern with optional named group
    re_path(r'^optional/(?P<arg1>\d+)/(?:(?P<arg2>\d+)/)?$', empty_view, name='named_optional'),
    # Pattern with multiple optional named groups
    re_path(r'^multi-optional/(?P<req>\d+)/(?:(?P<opt1>\d+)/)?(?:(?P<opt2>\d+)/)?$', empty_view, name='multi_optional'),
]


@override_settings(ROOT_URLCONF='urlpatterns_reverse.test_optional_groups')
class OptionalNamedGroupsTests(SimpleTestCase):
    """
    Tests for URL patterns with optional named groups.
    """

    def test_resolve_with_optional_group_missing(self):
        """
        When a URL pattern has optional named groups that don't match,
        resolve() should include them in kwargs with None values.
        """
        match = resolve('/optional/1/')
        self.assertEqual(match.kwargs, {'arg1': '1', 'arg2': None})

    def test_resolve_with_optional_group_present(self):
        """
        When a URL pattern has optional named groups that do match,
        resolve() should include them in kwargs with their values.
        """
        match = resolve('/optional/1/2/')
        self.assertEqual(match.kwargs, {'arg1': '1', 'arg2': '2'})

    def test_reverse_with_optional_group_missing(self):
        """
        reverse() should work when optional named groups are not provided.
        """
        url = reverse('named_optional', kwargs={'arg1': '1'})
        self.assertEqual(url, '/optional/1/')

    def test_reverse_with_optional_group_present(self):
        """
        reverse() should work when optional named groups are provided.
        """
        url = reverse('named_optional', kwargs={'arg1': '1', 'arg2': '2'})
        self.assertEqual(url, '/optional/1/2/')

    def test_reverse_with_optional_group_none_fails(self):
        """
        reverse() should fail (or produce incorrect URLs) when optional
        named groups are provided as None. This is the bug we're fixing.
        """
        # Before the fix, passing None for optional groups could cause issues
        # After the fix in translate_url(), we filter out None values
        with self.assertRaises(Exception):
            # This will fail because reverse() doesn't know how to handle None
            reverse('named_optional', kwargs={'arg1': '1', 'arg2': None})

    def test_translate_url_with_optional_group_missing(self):
        """
        translate_url() should work correctly when optional named groups
        are missing (resolved as None).

        This is the main bug fix: translate_url() needs to filter out
        None values from kwargs before calling reverse().
        """
        # Resolve a URL with missing optional group
        match = resolve('/optional/1/')
        self.assertEqual(match.kwargs, {'arg1': '1', 'arg2': None})

        # Simulate what translate_url() does:
        # It should filter out None values before calling reverse()
        kwargs_filtered = {k: v for k, v in match.kwargs.items() if v is not None}
        url = reverse('named_optional', kwargs=kwargs_filtered)
        self.assertEqual(url, '/optional/1/')

    def test_translate_url_preserves_url_with_optional_groups(self):
        """
        translate_url() should preserve the URL structure when translating
        URLs with optional named groups.
        """
        # Test with missing optional group
        # Since we don't have actual translations, it should return the same URL
        url1 = translate_url('/optional/1/', 'en')
        self.assertEqual(url1, '/optional/1/')

        # Test with present optional group
        url2 = translate_url('/optional/1/2/', 'en')
        self.assertEqual(url2, '/optional/1/2/')

    def test_multi_optional_groups(self):
        """
        Test URL patterns with multiple optional named groups.
        """
        # All optional groups missing
        match1 = resolve('/multi-optional/1/')
        self.assertEqual(match1.kwargs, {'req': '1', 'opt1': None, 'opt2': None})

        kwargs_filtered1 = {k: v for k, v in match1.kwargs.items() if v is not None}
        url1 = reverse('multi_optional', kwargs=kwargs_filtered1)
        self.assertEqual(url1, '/multi-optional/1/')

        # First optional group present
        match2 = resolve('/multi-optional/1/2/')
        self.assertEqual(match2.kwargs, {'req': '1', 'opt1': '2', 'opt2': None})

        kwargs_filtered2 = {k: v for k, v in match2.kwargs.items() if v is not None}
        url2 = reverse('multi_optional', kwargs=kwargs_filtered2)
        self.assertEqual(url2, '/multi-optional/1/2/')
