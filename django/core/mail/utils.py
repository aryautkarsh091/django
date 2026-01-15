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
            self._fqdn = self._encode_domain(socket.getfqdn())
        return self._fqdn

    def _encode_domain(self, domain):
        """
        Convert domain to punycode (IDNA encoding) if it contains non-ASCII
        characters. This ensures the domain can be used in email headers
        regardless of the email's encoding.
        """
        try:
            # Try to encode as ASCII - if it works, no conversion needed
            domain.encode('ascii')
            return domain
        except UnicodeEncodeError:
            # Domain contains non-ASCII characters, convert to punycode
            return domain.encode('idna').decode('ascii')


DNS_NAME = CachedDnsName()
