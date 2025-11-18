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
            self._fqdn = self.get_fqdn_punycode()
        return self._fqdn

    def get_fqdn_punycode(self):
        """
        Return the fully qualified domain name, converted to punycode if needed.
        This ensures compatibility with non-unicode email encodings.
        """
        fqdn = socket.getfqdn()
        try:
            # Try to encode as ASCII to check if conversion is needed
            fqdn.encode('ascii')
        except UnicodeEncodeError:
            # Convert non-ASCII domain to punycode (IDNA encoding)
            fqdn = fqdn.encode('idna').decode('ascii')
        return fqdn


DNS_NAME = CachedDnsName()
