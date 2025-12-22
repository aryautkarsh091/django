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
        - A dict of SSL-related environment variables.
        """
        def _mock_subprocess_run(*args, env=os.environ, **kwargs):
            self.subprocess_args = list(*args)
            self.pgpassword = env.get('PGPASSWORD')
            self.pgsslmode = env.get('PGSSLMODE')
            self.pgsslrootcert = env.get('PGSSLROOTCERT')
            self.pgsslcert = env.get('PGSSLCERT')
            self.pgsslkey = env.get('PGSSLKEY')
            return subprocess.CompletedProcess(self.subprocess_args, 0)
        with mock.patch('subprocess.run', new=_mock_subprocess_run):
            DatabaseClient.runshell_db(dbinfo)
        return (
            self.subprocess_args,
            {
                'PGPASSWORD': self.pgpassword,
                'PGSSLMODE': self.pgsslmode,
                'PGSSLROOTCERT': self.pgsslrootcert,
                'PGSSLCERT': self.pgsslcert,
                'PGSSLKEY': self.pgsslkey,
            }
        )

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
                }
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
                }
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
                }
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
                }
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
                'password': 'somepassword',
                'host': 'somehost',
                'port': '444',
                'sslmode': 'verify-ca',
                'sslrootcert': 'ca.crt',
                'sslcert': 'client_cert.crt',
                'sslkey': 'client_key.key',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': 'somepassword',
                    'PGSSLMODE': 'verify-ca',
                    'PGSSLROOTCERT': 'ca.crt',
                    'PGSSLCERT': 'client_cert.crt',
                    'PGSSLKEY': 'client_key.key',
                }
            )
        )

    def test_ssl_certificate_without_password(self):
        self.assertEqual(
            self._run_it({
                'database': 'dbname',
                'user': 'someuser',
                'host': 'somehost',
                'port': '444',
                'sslmode': 'require',
                'sslrootcert': 'root.crt',
                'sslcert': 'client.crt',
                'sslkey': 'client.key',
            }), (
                ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname'],
                {
                    'PGPASSWORD': None,
                    'PGSSLMODE': 'require',
                    'PGSSLROOTCERT': 'root.crt',
                    'PGSSLCERT': 'client.crt',
                    'PGSSLKEY': 'client.key',
                }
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
                }
            )
        )
