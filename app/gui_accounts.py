"""Account setup for the desktop UI; reuses the native identity and card format."""
from datetime import datetime
import secrets
from urllib.error import HTTPError, URLError

import login_web as login
from tls_diagnostics import error_codes, network_category


_INPUT_HINTS = {
    'import': 'Paste one complete REO1 transfer code from Outbreak Web, without extra characters.',
    'saved': 'Select a saved account or import its REO1 code.',
    'new': 'Use 1 to 15 letters and numbers for the username.',
    'unknown': 'Choose how to prepare the account.',
}


def _http_message(mode, status):
    if status == 409:
        hint = ('The code does not match the registered account. Copy its complete REO1 code again.'
                if mode == 'import' else
                'This name is already registered. Import the matching REO1 code or choose another name.')
    elif status == 429:
        hint = 'Too many requests. Wait a few minutes before trying again.'
    elif 500 <= status <= 599:
        hint = 'The account service reported a server error. Try again later.'
    else:
        hint = 'The account service did not accept the request. Try again later.'
    return f'HTTP {status}. {hint}'


_NETWORK_HINTS = {
    'certificate': 'The server certificate could not be verified. Check the system date, time and trusted certificates.',
    'tls': 'The secure connection failed. Check your system updates and network or proxy settings.',
    'dns': 'DNS lookup failed. Check your connection and DNS settings, then retry.',
    'timeout': 'The account service took too long to respond. Check your connection and retry.',
    'refused': 'The connection was refused. Check your firewall or proxy settings and retry later.',
    'connection': 'The connection to the account service was interrupted. Please retry.',
    'network': 'Could not reach the account service. Check your connection, firewall or proxy and retry.',
}


class AccountAttempt:
    """Keep only local labels and numeric codes. Never copy exception text into a report."""

    def __init__(self, mode):
        self.started = datetime.now().astimezone().isoformat(timespec='seconds')
        self.mode = mode if mode in ('import', 'new', 'saved') else 'unknown'
        self.stage = 'read'
        self.http = None

    def summary(self, result, error=None):
        fields = [f'[{self.started}] Account {self.mode}', f'stage={self.stage}', f'result={result}']
        if type(self.http) is int and 100 <= self.http <= 599:
            fields.append(f'HTTP={self.http}')
        elif isinstance(error, URLError):
            fields.append('error=URLError')
            error = error.reason
        fields.extend(error_codes(error))
        return ' '.join(fields)

    def failure(self, error):
        if self.stage in ('read', 'save_identity', 'save_preferences', 'cards') and isinstance(error.__context__, PermissionError):
            error = error.__context__
        if self.stage == 'register' or isinstance(error, URLError):
            self.stage = 'register'
            if isinstance(error, HTTPError):
                self.http = error.code
            if type(self.http) is int and 100 <= self.http <= 599:
                reason, message = 'http', _http_message(self.mode, self.http)
            else:
                cause = error.reason if isinstance(error, URLError) else error
                reason = network_category(cause)
                message = _NETWORK_HINTS[reason]
                if reason == 'certificate' and getattr(cause, 'verify_code', None) == 10:
                    message = 'A certificate in the server chain appears expired. Check the system date and time.'
        elif self.stage == 'validate':
            reason, message = 'invalid_input', _INPUT_HINTS[self.mode]
        elif self.stage == 'cards':
            reason = 'permission' if isinstance(error, PermissionError) else 'cards'
            message = 'Account saved. Check access to the memory-card folder and try again.'
        else:
            reason = 'permission' if isinstance(error, PermissionError) else 'storage'
            action = 'read' if self.stage == 'read' else 'save'
            prefix = 'Permission denied.' if reason == 'permission' else 'Local file error.'
            message = (f'{prefix} Could not {action} account data. Use Open credentials folder '
                       'to check file access. Keep your existing files.')
        if self.stage == 'cards':
            title = 'Memory-card setup failed'
        else:
            title = 'REO1 import failed' if self.mode == 'import' else 'Account setup failed'
        detail = (f'{title}. {message}\n\nFor help, use Copy diagnostic report. '
                  'Keep your transfer code and password private.')
        return {'type': 'account_error', 'message': detail, 'diagnostic': self.summary(reason, error),
                'tls_failure': reason in ('certificate', 'tls')}


def permission_message(action, path, error):
    """Describe local storage failures without exposing identity contents."""
    denied_path = error.filename or str(path)
    code = getattr(error, 'winerror', None) or error.errno
    suffix = f' (OS error {code})' if code is not None else ''
    return (f'Permission denied while {action}{suffix}.\n\n'
            f'Account file: {path}\nAccess denied to: {denied_path}\n\n'
            'This is a local file-access problem, not an invalid REO1 code. '
            'Check that your current user can read and write this folder and its account file. '
            'Files created under another user or an elevated session may have different permissions. '
            'Do not delete your saved identity or change permissions for the whole application.')


def load_accounts(path):
    try:
        return login.load_state(path)
    except PermissionError as error:
        raise ValueError(permission_message('reading saved accounts', path, error)) from None


def save_accounts(path, state):
    try:
        login.save_state(path, state)
    except PermissionError as error:
        raise ValueError(permission_message('saving the account', path, error)) from None


def create_saved_cards(name):
    """Generate cards for an existing local identity without re-registering it."""
    path = login.state_path()
    state = load_accounts(path)
    if not login.NAME.fullmatch(name) or name not in state['identities']:
        raise ValueError('Select a saved account before creating memory cards.')
    cards, _ = login.prepare_memory_card(name)
    state.setdefault('memory_cards', {})[name] = True
    save_accounts(path, state)
    return {'name': name, 'cards': [str(card) for card in cards]}


def prepare_account(mode, value, create_cards=None, *, attempt=None):
    attempt = attempt or AccountAttempt(mode)
    path = login.state_path()
    state = load_accounts(path)
    attempt.stage = 'validate'
    if mode == 'import':
        match = login.TRANSFER.fullmatch(value.strip())
        if not match:
            raise ValueError(_INPUT_HINTS['import'])
        name, token = match.groups()
    elif mode in ('new', 'saved'):
        name = value.strip()
        if not login.NAME.fullmatch(name):
            raise ValueError(_INPUT_HINTS[mode])
        if mode == 'saved' and name not in state['identities']:
            raise ValueError(_INPUT_HINTS['saved'])
        # Retain the token after an ambiguous request or a failed card export.
        token = state['identities'].get(name) or secrets.token_hex(16)
    else:
        raise ValueError(_INPUT_HINTS['unknown'])
    attempt.stage = 'save_identity'
    state['identities'][name] = token
    save_accounts(path, state)
    password = login.credential(name, token)
    attempt.stage = 'register'
    status = attempt.http = login.register(name, password)
    if not 200 <= status < 300:
        raise ValueError(_http_message(mode, status))
    attempt.stage = 'save_preferences'
    preferences = state.setdefault('memory_cards', {})
    if mode == 'new':
        preferences[name] = True
    elif mode == 'import':
        preferences[name] = bool(create_cards)
    state['last_name'] = name
    save_accounts(path, state)
    attempt.stage = 'cards'
    if preferences.get(name, True):
        cards, _ = login.prepare_memory_card(name)
    else:
        cards = login.existing_account_cards(name, login.generated_card_directory())
    attempt.stage = 'complete'
    return {'name': name, 'password': password, 'code': f'REO1-{name}-{token}',
            'cards': [str(card) for card in cards]}
