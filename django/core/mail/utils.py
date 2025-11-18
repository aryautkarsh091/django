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
            fqdn = socket.getfqdn()
            # Convert non-ASCII domain names to punycode (ASCII-compatible encoding)
            # to prevent encoding errors in Message-ID headers when using non-unicode
            # email encodings like iso-8859-1.
            try:
                fqdn.encode('ascii')
            except UnicodeEncodeError:
                fqdn = fqdn.encode('idna').decode('ascii')
            self._fqdn = fqdn
        return self._fqdn


DNS_NAME = CachedDnsName()
