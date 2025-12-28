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
        subprocess.run(). It returns a dict with:
        - args: The command line list
        - env: A dict of captured environment variables (PGPASSWORD, PGSSLMODE, etc.)
        """
        def _mock_subprocess_run(*args, env=os.environ, **kwargs):
            self.subprocess_args = list(*args)
            self.env = {
                'PGPASSWORD': env.get('PGPASSWORD'),
                'PGSSLMODE': env.get('PGSSLMODE'),
                'PGSSLROOTCERT': env.get('PGSSLROOTCERT'),
                'PGSSLCERT': env.get('PGSSLCERT'),
                'PGSSLKEY': env.get('PGSSLKEY'),
            }
            return subprocess.CompletedProcess(self.subprocess_args, 0)
        with mock.patch('subprocess.run', new=_mock_subprocess_run):
            DatabaseClient.runshell_db(dbinfo)
        return {'args': self.subprocess_args, 'env': self.env}

    def test_basic(self):
        result = self._run_it({
            'database': 'dbname',
            'user': 'someuser',
            'password': 'somepassword',
            'host': 'somehost',
            'port': '444',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertEqual(result['env']['PGPASSWORD'], 'somepassword')

    def test_nopass(self):
        result = self._run_it({
            'database': 'dbname',
            'user': 'someuser',
            'host': 'somehost',
            'port': '444',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertIsNone(result['env']['PGPASSWORD'])

    def test_column(self):
        result = self._run_it({
            'database': 'dbname',
            'user': 'some:user',
            'password': 'some:password',
            'host': '::1',
            'port': '444',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'some:user', '-h', '::1', '-p', '444', 'dbname']
        )
        self.assertEqual(result['env']['PGPASSWORD'], 'some:password')

    def test_accent(self):
        username = 'rôle'
        password = 'sésame'
        result = self._run_it({
            'database': 'dbname',
            'user': username,
            'password': password,
            'host': 'somehost',
            'port': '444',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', username, '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertEqual(result['env']['PGPASSWORD'], password)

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
        result = self._run_it({
            'database': 'dbname',
            'user': 'someuser',
            'password': 'somepassword',
            'host': 'somehost',
            'port': '444',
            'sslmode': 'verify-ca',
            'sslrootcert': '/path/to/ca.crt',
            'sslcert': '/path/to/client.crt',
            'sslkey': '/path/to/client.key',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertEqual(result['env']['PGPASSWORD'], 'somepassword')
        self.assertEqual(result['env']['PGSSLMODE'], 'verify-ca')
        self.assertEqual(result['env']['PGSSLROOTCERT'], '/path/to/ca.crt')
        self.assertEqual(result['env']['PGSSLCERT'], '/path/to/client.crt')
        self.assertEqual(result['env']['PGSSLKEY'], '/path/to/client.key')

    def test_ssl_certificate_without_password(self):
        result = self._run_it({
            'database': 'dbname',
            'user': 'someuser',
            'host': 'somehost',
            'port': '444',
            'sslmode': 'require',
            'sslrootcert': '/path/to/ca.crt',
            'sslcert': '/path/to/client.crt',
            'sslkey': '/path/to/client.key',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertIsNone(result['env']['PGPASSWORD'])
        self.assertEqual(result['env']['PGSSLMODE'], 'require')
        self.assertEqual(result['env']['PGSSLROOTCERT'], '/path/to/ca.crt')
        self.assertEqual(result['env']['PGSSLCERT'], '/path/to/client.crt')
        self.assertEqual(result['env']['PGSSLKEY'], '/path/to/client.key')

    def test_ssl_mode_only(self):
        result = self._run_it({
            'database': 'dbname',
            'user': 'someuser',
            'host': 'somehost',
            'port': '444',
            'sslmode': 'require',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertEqual(result['env']['PGSSLMODE'], 'require')
        self.assertIsNone(result['env']['PGSSLROOTCERT'])
        self.assertIsNone(result['env']['PGSSLCERT'])
        self.assertIsNone(result['env']['PGSSLKEY'])

    def test_ssl_rootcert_only(self):
        result = self._run_it({
            'database': 'dbname',
            'user': 'someuser',
            'host': 'somehost',
            'port': '444',
            'sslrootcert': '/path/to/ca.crt',
        })
        self.assertEqual(
            result['args'],
            ['psql', '-U', 'someuser', '-h', 'somehost', '-p', '444', 'dbname']
        )
        self.assertIsNone(result['env']['PGSSLMODE'])
        self.assertEqual(result['env']['PGSSLROOTCERT'], '/path/to/ca.crt')
        self.assertIsNone(result['env']['PGSSLCERT'])
        self.assertIsNone(result['env']['PGSSLKEY'])
