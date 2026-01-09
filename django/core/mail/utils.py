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
            self._fqdn = self._encode_dns_name(socket.getfqdn())
        return self._fqdn

    def _encode_dns_name(self, name):
        """
        Convert a domain name to punycode (IDNA encoding) if it contains
        non-ASCII characters. This ensures compatibility with email headers
        that require ASCII-only values.
        """
        try:
            name.encode('ascii')
        except UnicodeEncodeError:
            # Convert to punycode (IDNA encoding)
            name = name.encode('idna').decode('ascii')
        return name


DNS_NAME = CachedDnsName()
