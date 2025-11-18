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
        Convert domain name to punycode (ASCII-compatible encoding) if needed.
        This ensures domain names work in email headers with any encoding.
        """
        try:
            name.encode('ascii')
        except UnicodeEncodeError:
            # Convert to punycode for internationalized domain names (IDN)
            name = name.encode('idna').decode('ascii')
        return name


DNS_NAME = CachedDnsName()
