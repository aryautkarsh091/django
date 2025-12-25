"""
Email message and email sending related helper functions.
"""

import socket


# Cache the hostname, but do it lazily: socket.getfqdn() can take a couple of
# seconds, which slows down the restart of the server.
class CachedDnsName:
    def __str__(self):
        return self.get_fqdn()

    def get_fqdn(self):
        if not hasattr(self, '_fqdn'):
            self._fqdn = self.punycode(socket.getfqdn())
        return self._fqdn

    @staticmethod
    def punycode(domain):
        """Convert domain to punycode if it contains non-ASCII characters."""
        try:
            domain.encode('ascii')
            return domain
        except UnicodeEncodeError:
            return domain.encode('idna').decode('ascii')


DNS_NAME = CachedDnsName()
