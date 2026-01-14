import os
import signal
import subprocess
from unittest import mock

from django.db.backends.postgresql.client import DatabaseClient
from django.test import SimpleTestCase


class PostgreSqlDbshellCommandTestCase(SimpleTestCase):

    def _run_it(self, dbinfo):
        """
        That function invokes the runshell command, while mocking
        subprocess.run(). It returns a 2-tuple with:
        - The command line list
        - A dict of environment variables related to PostgreSQL.
        """
        def _mock_subprocess_run(*args, env=os.environ, **kwargs):
            self.subprocess_args = list(*args)
            self.pg_env = {
                'PGPASSWORD': env.get('PGPASSWORD'),
                'PGSSLMODE': env.get('PGSSLMODE'),
                'PGSSLROOTCERT': env.get('PGSSLROOTCERT'),
                'PGSSLCERT': env.get('PGSSLCERT'),
                'PGSSLKEY': env.get('PGSSLKEY'),
            }
            return subprocess.CompletedProcess(self.subprocess_args, 0)
        with mock.patch('subprocess.run', new=_mock_subprocess_run):
            DatabaseClient.runshell_db(dbinfo)
        return self.subprocess_args, self.pg_env

    def test_basic(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'password': 'somepassword',
                'host': 'somehost',
                'port': '444',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': 'somepassword',
                    'PGSSLMODE': None,
                    'PGSSLROOTCERT': None,
                    'PGSSLCERT': None,
                    'PGSSLKEY': None,
                },
            )
        )

    def test_nopass(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'host': 'somehost',
                'port': '444',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': None,
                    'PGSSLMODE': None,
                    'PGSSLROOTCERT': None,
                    'PGSSLCERT': None,
                    'PGSSLKEY': None,
                },
            )
        )

    def test_column(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'some:user',
                'password': 'some:password',
                'host': '::1',
                'port': '444',
            }), (
                ['psql', '-U', 'some:user', '-h', '::1', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': 'some:password',
                    'PGSSLMODE': None,
                    'PGSSLROOTCERT': None,
                    'PGSSLCERT': None,
                    'PGSSLKEY': None,
                },
            )
        )

    def test_accent(self):
        username = 'rôle'
        password = 'sésame'
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': username,
                'password': password,
                'host': 'somehost',
                'port': '444',
            }), (
                ['psql', '-U', username, '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': password,
                    'PGSSLMODE': None,
                    'PGSSLROOTCERT': None,
                    'PGSSLCERT': None,
                    'PGSSLKEY': None,
                },
            )
        )

    def test_sigint_handler(self):
        """SIGINT is ignored in Python and passed to psql to abort quries."""
        def _mock_subprocess_run(*args, **kwargs):
            handler = signal.getsignal(signal.SIGINT)
            self.assertEqual(handler, signal.SIG_IGN)

        sigint_handler = signal.getsignal(signal.SIGINT)
        # The default handler isn't SIG_IGN.
        self.assertNotEqual(sigint_handler, signal.SIG_IGN)
        with mock.patch('subprocess.run', new=_mock_subprocess_run):
            DatabaseClient.runshell_db({})
        # dbshell restores the original handler.
        self.assertEqual(sigint_handler, signal.getsignal(signal.SIGINT))

    def test_ssl_certificate(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'host': 'somehost',
                'port': '444',
                'sslmode': 'verify-ca',
                'sslrootcert': '/path/to/ca.crt',
                'sslcert': '/path/to/client.crt',
                'sslkey': '/path/to/client.key',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': None,
                    'PGSSLMODE': 'verify-ca',
                    'PGSSLROOTCERT': '/path/to/ca.crt',
                    'PGSSLCERT': '/path/to/client.crt',
                    'PGSSLKEY': '/path/to/client.key',
                },
            )
        )

    def test_ssl_certificate_with_password(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'password': 'somepassword',
                'host': 'somehost',
                'port': '444',
                'sslmode': 'verify-full',
                'sslrootcert': '/path/to/ca.crt',
                'sslcert': '/path/to/client.crt',
                'sslkey': '/path/to/client.key',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': 'somepassword',
                    'PGSSLMODE': 'verify-full',
                    'PGSSLROOTCERT': '/path/to/ca.crt',
                    'PGSSLCERT': '/path/to/client.crt',
                    'PGSSLKEY': '/path/to/client.key',
                },
            )
        )

    def test_ssl_mode_only(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'host': 'somehost',
                'port': '444',
                'sslmode': 'require',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': None,
                    'PGSSLMODE': 'require',
                    'PGSSLROOTCERT': None,
                    'PGSSLCERT': None,
                    'PGSSLKEY': None,
                },
            )
        )

    def test_ssl_rootcert_only(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'host': 'somehost',
                'port': '444',
                'sslrootcert': '/path/to/ca.crt',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': None,
                    'PGSSLMODE': None,
                    'PGSSLROOTCERT': '/path/to/ca.crt',
                    'PGSSLCERT': None,
                    'PGSSLKEY': None,
                },
            )
        )

    def test_ssl_client_cert_only(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'host': 'somehost',
                'port': '444',
                'sslcert': '/path/to/client.crt',
                'sslkey': '/path/to/client.key',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': None,
                    'PGSSLMODE': None,
                    'PGSSLROOTCERT': None,
                    'PGSSLCERT': '/path/to/client.crt',
                    'PGSSLKEY': '/path/to/client.key',
                },
            )
        )
