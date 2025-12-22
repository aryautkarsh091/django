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
        Convert a domain name to ASCII-compatible encoding (punycode/IDNA).
        This ensures that non-ASCII domain names can be used in email headers
        regardless of the email encoding setting.
        """
        try:
            # Try to encode as ASCII first - if it works, no conversion needed
            name.encode('ascii')
            return name
        except UnicodeEncodeError:
            # If the domain contains non-ASCII characters, encode to punycode
            return name.encode('idna').decode('ascii')


DNS_NAME = CachedDnsName()
