"""Verified TLS for Outbreak Web, independent of stale OS intermediates."""
import ssl

import certifi


def client_context():
    # A fresh context avoids session reuse. Only public CA roots are loaded,
    # so the server must provide the current intermediates on each connection.
    return ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH, cafile=certifi.where())
