"""
Test that ModelBackend.authenticate() doesn't make database queries
when username or password is None.
"""
from datetime import date

from django.contrib.auth import authenticate
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from .models import CustomUser


class NoneCredentialsTest(TestCase):
    """
    Tests to verify that no database queries or expensive operations
    are performed when username or password is None.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass'
        )

    def test_username_none_no_query(self):
        """
        Verify no database query is made when username is None.
        This specifically tests the issue where a query like
        'WHERE username IS NULL' was being executed.
        """
        with self.assertNumQueries(0):
            result = authenticate(username=None, password='somepass')
            self.assertIsNone(result)

    def test_password_none_no_query(self):
        """
        Verify no database query is made when password is None.
        """
        with self.assertNumQueries(0):
            result = authenticate(username='testuser', password=None)
            self.assertIsNone(result)

    def test_both_none_no_query(self):
        """
        Verify no database query is made when both username and password are None.
        """
        with self.assertNumQueries(0):
            result = authenticate(username=None, password=None)
            self.assertIsNone(result)

    def test_valid_credentials_makes_query(self):
        """
        Verify that valid credentials still work correctly and make queries.
        """
        # Should make at least one query to fetch the user
        with self.assertNumQueries(1):
            result = authenticate(username='testuser', password='testpass')
            self.assertEqual(result, self.user)

    def test_backend_direct_call_username_none(self):
        """
        Test calling the backend directly with username=None.
        """
        backend = ModelBackend()
        with self.assertNumQueries(0):
            result = backend.authenticate(None, username=None, password='test')
            self.assertIsNone(result)

    def test_backend_direct_call_password_none(self):
        """
        Test calling the backend directly with password=None.
        """
        backend = ModelBackend()
        with self.assertNumQueries(0):
            result = backend.authenticate(None, username='test', password=None)
            self.assertIsNone(result)


@override_settings(AUTH_USER_MODEL='auth_tests.CustomUser')
class CustomUserNoneCredentialsTest(TestCase):
    """
    Tests to verify that no database queries are made when username/password
    is None, even with custom user models that use a different USERNAME_FIELD.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = CustomUser.custom_objects.create_user(
            email='test@example.com',
            password='testpass',
            date_of_birth=date(1990, 1, 1),
            first_name='Test'
        )

    def test_username_field_none_no_query(self):
        """
        Verify no database query is made when the USERNAME_FIELD (email) is None.
        """
        with self.assertNumQueries(0):
            result = authenticate(email=None, password='somepass')
            self.assertIsNone(result)

    def test_password_none_no_query(self):
        """
        Verify no database query is made when password is None.
        """
        with self.assertNumQueries(0):
            result = authenticate(email='test@example.com', password=None)
            self.assertIsNone(result)

    def test_both_none_no_query(self):
        """
        Verify no database query is made when both email and password are None.
        """
        with self.assertNumQueries(0):
            result = authenticate(email=None, password=None)
            self.assertIsNone(result)

    def test_valid_credentials_makes_query(self):
        """
        Verify that valid credentials still work correctly with custom user model.
        """
        # Should make at least one query to fetch the user
        with self.assertNumQueries(1):
            result = authenticate(email='test@example.com', password='testpass')
            self.assertEqual(result, self.user)
