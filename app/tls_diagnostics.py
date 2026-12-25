"""Safe error details and a separate, read-only TLS check for the desktop report."""
from datetime import datetime, timezone
import hashlib
import re
import socket
import ssl


def network_category(error):
    if isinstance(error, ssl.SSLCertVerificationError):
        return 'certificate'
    if isinstance(error, ssl.SSLError):
        return 'tls'
    if isinstance(error, socket.gaierror):
        return 'dns'
    if isinstance(error, TimeoutError):
        return 'timeout'
    if isinstance(error, ConnectionRefusedError):
        return 'refused'
    if isinstance(error, ConnectionError):
        return 'connection'
    return 'network'


def error_codes(error):
    for key in ('errno', 'winerror', 'verify_code'):
        number = getattr(error, key, None)
        if type(number) is int:
            yield f'{key}={number}'
    if isinstance(error, ssl.SSLCertVerificationError):
        reason = {9: 'not_yet_valid', 10: 'expired', 18: 'self_signed',
                  19: 'self_signed_in_chain', 20: 'issuer_unavailable',
                  21: 'unable_to_verify_leaf', 23: 'revoked', 62: 'hostname_mismatch'}
        code = getattr(error, 'verify_code', None)
        if type(code) is int and code in reason:
            yield 'verification=' + reason[code]
    elif isinstance(error, ssl.SSLError):
        reason = getattr(error, 'reason', None)
        if reason in ('WRONG_VERSION_NUMBER', 'UNEXPECTED_EOF_WHILE_READING',
                      'TLSV1_ALERT_PROTOCOL_VERSION', 'SSLV3_ALERT_HANDSHAKE_FAILURE'):
            yield 'tls_reason=' + reason


def certificate_details(der, now):
    from cryptography import x509

    cert = x509.load_der_x509_certificate(der)
    issuer = []
    for key in (x509.NameOID.ORGANIZATION_NAME, x509.NameOID.COMMON_NAME):
        values = cert.issuer.get_attributes_for_oid(key)
        if values:
            value = values[0].value
            if (isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9 .,'()&_-]{1,80}", value)
                    and not re.search(r'REO1|[0-9a-f]{12}', value, re.I)):
                issuer.append(value)
    start, end = cert.not_valid_before_utc, cert.not_valid_after_utc
    validity = 'expired' if now > end else 'not_yet_valid' if now < start else 'in_range'
    return (f'issuer={" / ".join(issuer) or "unavailable"} '
            f'not_before={start.isoformat()} not_after={end.isoformat()} '
            f'validity={validity} sha256={hashlib.sha256(der).hexdigest()}')


def probe(host):
    """Inspect only the presented certificates. Never send HTTP, credentials or game data."""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    lines = [f'Direct TLS probe (separate connection, unverified) host={host} UTC={now.isoformat()}']
    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        with socket.create_connection((host, 443), timeout=3) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls:
                chain = getattr(tls, 'get_unverified_chain', None)
                certificates = chain() if chain else [tls.getpeercert(binary_form=True)]
                lines.append(f'TLS={tls.version()} chain={"presented" if chain else "leaf_only"} '
                             f'certificates={len(certificates)}')
        for index, der in enumerate(certificates[:8]):
            try:
                lines.append(f'  cert[{index}] ' + certificate_details(der, now))
            except Exception:
                lines.append(f'  cert[{index}] metadata unavailable')
    except Exception as error:
        lines.append('Probe failed: ' + ' '.join([network_category(error), *error_codes(error)]))
    return lines
