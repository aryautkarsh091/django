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
        Convert domain name to punycode (IDNA encoding) to handle non-ASCII
        hostnames. This ensures the DNS name can be used in email headers
        with any encoding.
        """
        try:
            # Try to encode as ASCII first - if it works, no conversion needed
            name.encode('ascii')
            return name
        except UnicodeEncodeError:
            # Convert to punycode using IDNA encoding
            return name.encode('idna').decode('ascii')


DNS_NAME = CachedDnsName()
