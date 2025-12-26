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
            self._fqdn = self._encode_fqdn(socket.getfqdn())
        return self._fqdn

    def _encode_fqdn(self, fqdn):
        """
        Convert the domain name to ASCII-compatible encoding (punycode) if needed.
        This ensures that non-ASCII domain names work correctly in email headers
        regardless of the email encoding setting.
        """
        try:
            fqdn.encode('ascii')
        except UnicodeEncodeError:
            # Convert non-ASCII domain to punycode (IDNA encoding)
            fqdn = fqdn.encode('idna').decode('ascii')
        return fqdn


DNS_NAME = CachedDnsName()
