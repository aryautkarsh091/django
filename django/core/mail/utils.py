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
            self._fqdn = socket.getfqdn()
            # Encode hostname to punycode (IDNA) for use in email headers.
            # This ensures non-ASCII hostnames work with all email encodings.
            try:
                self._fqdn.encode('ascii')
            except UnicodeEncodeError:
                self._fqdn = self._fqdn.encode('idna').decode('ascii')
        return self._fqdn


DNS_NAME = CachedDnsName()
