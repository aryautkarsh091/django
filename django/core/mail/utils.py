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
        return self._fqdn


DNS_NAME = CachedDnsName()


def punycode(domain):
    """
    Convert a domain name to punycode (ASCII-compatible encoding).
    This is necessary for internationalized domain names (IDN) to be used
    in email headers that require ASCII encoding.
    """
    try:
        return domain.encode('ascii').decode('ascii')
    except UnicodeEncodeError:
        return domain.encode('idna').decode('ascii')
