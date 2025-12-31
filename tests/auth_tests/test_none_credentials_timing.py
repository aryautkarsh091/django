"""
Tests to verify timing attack prevention is not affected by the fix
for None credentials.
"""
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.hashers import MD5PasswordHasher
from django.contrib.auth.models import User
from django.test import TestCase, override_settings


class CountingMD5PasswordHasher(MD5PasswordHasher):
    """Hasher that counts how many times it computes a hash."""

    calls = 0

    def encode(self, *args, **kwargs):
        type(self).calls += 1
        return super().encode(*args, **kwargs)


class TimingAttackPreventionTest(TestCase):
    """
    Verify that timing attack prevention (#20760) is not compromised by the
    fix that prevents queries when username/password is None.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('testuser', 'test@example.com', 'testpass')

    @override_settings(PASSWORD_HASHERS=[
        'auth_tests.test_none_credentials_timing.CountingMD5PasswordHasher'
    ])
    def test_timing_attack_prevention_existing_user(self):
        """
        When a valid username but wrong password is provided, the hasher
        should still be called once for timing attack prevention.
        """
        # Re-set the password because PASSWORD_HASHERS is overridden
        self.user.set_password('testpass')
        self.user.save()

        backend = ModelBackend()
        CountingMD5PasswordHasher.calls = 0

        # Wrong password for existing user
        result = backend.authenticate(None, username='testuser', password='wrongpass')

        self.assertIsNone(result)
        # Hasher should be called once for the password check
        self.assertEqual(CountingMD5PasswordHasher.calls, 1)

    @override_settings(PASSWORD_HASHERS=[
        'auth_tests.test_none_credentials_timing.CountingMD5PasswordHasher'
    ])
    def test_timing_attack_prevention_nonexistent_user(self):
        """
        When an invalid username is provided, the hasher should still be
        called once for timing attack prevention.
        """
        backend = ModelBackend()
        CountingMD5PasswordHasher.calls = 0

        # Non-existent user
        result = backend.authenticate(None, username='nonexistent', password='somepass')

        self.assertIsNone(result)
        # Hasher should be called once to prevent timing attacks
        self.assertEqual(CountingMD5PasswordHasher.calls, 1)

    @override_settings(PASSWORD_HASHERS=[
        'auth_tests.test_none_credentials_timing.CountingMD5PasswordHasher'
    ])
    def test_no_timing_attack_concern_with_none_credentials(self):
        """
        When username or password is None (credentials for another backend),
        the hasher should NOT be called since we exit early. This is acceptable
        because different backends have different timing characteristics anyway.
        """
        backend = ModelBackend()
        CountingMD5PasswordHasher.calls = 0

        # None username (credentials for another backend)
        result = backend.authenticate(None, username=None, password='somepass')

        self.assertIsNone(result)
        # Hasher should NOT be called since we exit early
        self.assertEqual(CountingMD5PasswordHasher.calls, 0)

        CountingMD5PasswordHasher.calls = 0

        # None password (credentials for another backend)
        result = backend.authenticate(None, username='testuser', password=None)

        self.assertIsNone(result)
        # Hasher should NOT be called since we exit early
        self.assertEqual(CountingMD5PasswordHasher.calls, 0)
