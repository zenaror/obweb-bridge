"""Keep a service available across transport loss, without a session deadline."""
import asyncio
from urllib.parse import urlsplit

import bridge_tls
from tls_diagnostics import error_codes, network_category


def websocket_connection(url, origin=None):
    try:
        from websockets.asyncio.client import connect
    except ImportError:
        raise RuntimeError('Install requirements.txt in the virtual environment described in the README') from None
    # Custom gateways may rely on a private CA installed by their operator.
    target = urlsplit(url)
    options = {}
    if target.scheme == 'wss' and target.hostname == 'outbreakweb.com':
        options['ssl'] = bridge_tls.client_context()
    return connect(url, origin=origin, compression=None, proxy=None,
                   open_timeout=15, close_timeout=3, max_size=65535, max_queue=32,
                   ping_interval=20, ping_timeout=20, **options)


class Reconnect(Exception):
    """A transport session ended; retain local resources and try a new session."""

    def __init__(self, reason='', *, stage=None):
        super().__init__(reason)
        self.stage = stage


SAFE_REASONS = {
    'Remote gateway ARP did not respond', 'Remote DHCP lease expired',
    'Remote DHCP rejected renewal', 'Remote DHCP configuration changed',
    'Remote network setup unavailable', 'WebSocket closed by the server',
    'WSS transport interrupted', 'Invalid Ethernet frame from WSS',
    'Remote DHCP unavailable', 'Remote DHCP changed the tunnel network',
    'Remote DHCP network conflicts with local routing',
}


def reconnect_details(error):
    """Only local reason labels and numeric codes; never remote exception text."""
    reason = str(error)
    details = [reason if reason in SAFE_REASONS else 'Transport session interrupted']
    cause = error.__cause__
    if error.stage:
        details.append(f'stage={error.stage}')
    if isinstance(cause, OSError):
        category = network_category(cause)
        details.append('OS/network error' if category == 'network' else category)
        details.extend(error_codes(cause))
    if cause is not None:
        from websockets.exceptions import ConnectionClosed, InvalidHandshake, InvalidStatus
        if isinstance(cause, InvalidStatus):
            status = getattr(cause.response, 'status_code', None)
            if type(status) is int:
                details.append(f'WebSocket handshake rejected; HTTP status={status}')
        elif isinstance(cause, InvalidHandshake):
            details.append('WebSocket handshake failed')
        if isinstance(cause, ConnectionClosed):
            details.append('WebSocket connection closed')
            for label, close in (('received', cause.rcvd), ('sent', cause.sent)):
                if close is not None and isinstance(close.code, int):
                    details.append(f'close_{label}={close.code}')
            if cause.rcvd is None:
                details.append('no close frame received')
        if not isinstance(cause, OSError) and isinstance(cause.__cause__, OSError):
            details.append('underlying=' + network_category(cause.__cause__))
            details.extend(error_codes(cause.__cause__))
    return '; '.join(details)


async def serve(session, log, *, pause=asyncio.sleep):
    delay = 1
    while True:
        started = asyncio.get_running_loop().time()
        try:
            await session()
        except Reconnect as error:
            if asyncio.get_running_loop().time() - started >= 30:
                delay = 1
            elapsed = asyncio.get_running_loop().time() - started
            log(f'Tunnel offline; reconnecting in {delay}s. The application remains available. '
                f'Reason: {reconnect_details(error)}; session duration={elapsed:.1f}s.')
            await pause(delay)
            delay = min(delay * 2, 30)
        else:
            return
