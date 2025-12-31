"""
Tests for ModelBackend behavior with None credentials.

Refs #<ticket_number> - ModelBackend.authenticate() shouldn't make a database
query when username is None (which typically happens when credentials are
provided for another backend).
"""
from django.contrib.auth import authenticate
from django.contrib.auth.backends import BaseBackend, ModelBackend
from django.contrib.auth.models import User
from django.test import TestCase, override_settings


class ModelBackendNoneCredentialsTest(TestCase):
    """Tests for ModelBackend behavior with None credentials."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('testuser', 'test@example.com', 'testpass')

    def test_authenticate_with_none_username_no_query(self):
        """
        ModelBackend.authenticate() should not make a database query when
        username is None (typically when credentials are for another backend).
        """
        backend = ModelBackend()

        # Authenticate with None username should not make a query
        with self.assertNumQueries(0):
            result = backend.authenticate(None, username=None, password='test')
            self.assertIsNone(result)

    def test_authenticate_with_none_password_no_query(self):
        """
        ModelBackend.authenticate() should not make a database query when
        password is None (typically when credentials are for another backend).
        """
        backend = ModelBackend()

        # Authenticate with None password should not make a query
        with self.assertNumQueries(0):
            result = backend.authenticate(None, username='testuser', password=None)
            self.assertIsNone(result)

    def test_authenticate_with_none_username_and_password_no_query(self):
        """
        ModelBackend.authenticate() should not make a database query when both
        username and password are None.
        """
        backend = ModelBackend()

        # Authenticate with both None should not make a query
        with self.assertNumQueries(0):
            result = backend.authenticate(None, username=None, password=None)
            self.assertIsNone(result)

    def test_authenticate_via_kwargs_none_username_no_query(self):
        """
        Test when username comes from kwargs and is None.
        """
        backend = ModelBackend()

        # When username comes from kwargs and is None
        with self.assertNumQueries(0):
            result = backend.authenticate(None, username=None, password='test')
            self.assertIsNone(result)

    def test_authenticate_with_valid_credentials_still_works(self):
        """
        Verify that authentication with valid credentials still works.
        """
        backend = ModelBackend()

        # Authenticate with valid credentials should still work
        with self.assertNumQueries(1):
            result = backend.authenticate(None, username='testuser', password='testpass')
            self.assertEqual(result, self.user)

    def test_authenticate_with_invalid_credentials_still_works(self):
        """
        Verify that authentication with invalid credentials still runs the
        hasher once for timing attack prevention.
        """
        backend = ModelBackend()

        # Authenticate with wrong password should still run hasher for timing
        with self.assertNumQueries(1):
            result = backend.authenticate(None, username='testuser', password='wrongpass')
            self.assertIsNone(result)


class CustomTokenBackend(BaseBackend):
    """
    Custom backend that uses a token instead of username/password.
    This simulates a common use case where another backend handles
    different types of credentials.
    """
    def authenticate(self, request, token=None):
        if token == 'valid-token':
            try:
                return User.objects.get(username='testuser')
            except User.DoesNotExist:
                return None
        return None


class MultipleBackendsTest(TestCase):
    """
    Tests to verify ModelBackend doesn't make useless queries when
    used alongside other authentication backends.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('testuser', 'test@example.com', 'testpass')

    @override_settings(AUTHENTICATION_BACKENDS=[
        'django.contrib.auth.backends.ModelBackend',
        'auth_tests.test_none_credentials.CustomTokenBackend',
    ])
    def test_token_backend_does_not_trigger_modelbackend_query(self):
        """
        When authenticating with a token (for another backend), ModelBackend
        should not make a database query since username is None.
        """
        # Authenticate with token should only make 1 query (from CustomTokenBackend),
        # not 2 queries (ModelBackend should exit early without querying)
        with self.assertNumQueries(1):
            result = authenticate(token='valid-token')
            self.assertEqual(result, self.user)

    @override_settings(AUTHENTICATION_BACKENDS=[
        'django.contrib.auth.backends.ModelBackend',
        'auth_tests.test_none_credentials.CustomTokenBackend',
    ])
    def test_invalid_token_does_not_trigger_modelbackend_query(self):
        """
        When authenticating with an invalid token (for another backend),
        ModelBackend should not make any database query.
        """
        # Authenticate with invalid token should make 0 queries
        # (both backends should exit early)
        with self.assertNumQueries(0):
            result = authenticate(token='invalid-token')
            self.assertIsNone(result)

    @override_settings(AUTHENTICATION_BACKENDS=[
        'django.contrib.auth.backends.ModelBackend',
        'auth_tests.test_none_credentials.CustomTokenBackend',
    ])
    def test_username_password_still_works_with_multiple_backends(self):
        """
        Traditional username/password authentication should still work
        when multiple backends are configured.
        """
        # Authenticate with username/password should work normally
        with self.assertNumQueries(1):
            result = authenticate(username='testuser', password='testpass')
            self.assertEqual(result, self.user)
