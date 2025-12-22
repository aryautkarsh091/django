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

    def get_fqdn_punycode(self):
        """
        Return the FQDN as a punycode-encoded ASCII string.

        This is necessary for use in email headers like Message-ID, where
        non-ASCII characters can cause encoding issues when the email
        encoding is not UTF-8.
        """
        if not hasattr(self, '_fqdn_punycode'):
            fqdn = self.get_fqdn()
            try:
                # Try to encode as ASCII first (no conversion needed)
                fqdn.encode('ascii')
                self._fqdn_punycode = fqdn
            except UnicodeEncodeError:
                # If it contains non-ASCII characters, convert to punycode
                self._fqdn_punycode = fqdn.encode('idna').decode('ascii')
        return self._fqdn_punycode


DNS_NAME = CachedDnsName()
