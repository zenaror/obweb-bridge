#!/usr/bin/env python3
"""Prepare an Outbreak Web identity. This is separate from packet forwarding."""
import hashlib
import json
import os
from pathlib import Path
from paths import ROOT
import re
import secrets
import tempfile
import urllib.error
import urllib.request

import bridge_tls
from memory_card import ensure_account_cards, existing_account_cards
from user_privileges import require_regular_user

REGISTER_URL = 'https://outbreakweb.com/api/kk/register'
NAME = re.compile(r'[A-Za-z0-9]{1,15}\Z')
TRANSFER = re.compile(r'REO1-([A-Za-z0-9]{1,15})-([0-9a-f]{32})\Z')


def credential(name, token):
    if not NAME.fullmatch(name) or not re.fullmatch(r'[0-9a-f]{32}', token):
        raise ValueError('Invalid identity')
    return hashlib.sha256(f'reo-web:{name}:{token}'.encode()).hexdigest()[:12]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def account_opener():
    https = urllib.request.HTTPSHandler(context=bridge_tls.client_context())
    return urllib.request.build_opener(NoRedirect(), https)


def register(name, secret, opener=None):
    """Never print remote bodies, request bodies, headers or secrets."""
    request = urllib.request.Request(
        REGISTER_URL,
        data=json.dumps({'name': name, 'credential': secret}).encode(),
        headers={'Content-Type': 'application/json', 'Origin': 'https://outbreakweb.com',
                 'Referer': 'https://outbreakweb.com/file1/', 'User-Agent': 'Mozilla/5.0'},
        method='POST')
    opener = opener or account_opener()
    try:
        with opener.open(request, timeout=20) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def state_path():
    base = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state')))
    return base / 'outbreak-web-login' / 'identities.json'


def load_state(path):
    # Path.exists() can also return False on access errors in recent Python versions.
    try:
        contents = path.read_text()
    except FileNotFoundError:
        return {'identities': {}}
    value = json.loads(contents)
    if not isinstance(value, dict) or not isinstance(value.get('identities'), dict):
        raise ValueError('Invalid local state')
    for key in ('memory_cards', 'pending_memory_cards'):
        preferences = value.get(key, {})
        if not isinstance(preferences, dict) or any(type(flag) is not bool for flag in preferences.values()):
            raise ValueError('Invalid local memory-card preferences')
    for name, token in value['identities'].items():
        credential(name, token)
    return value


def save_state(path, value):
    require_regular_user()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != 'nt':
        os.chmod(path.parent, 0o700)
    fd, tmp = tempfile.mkstemp(prefix='.identity-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(value, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def generated_card_directory(container=False):
    if container:
        return state_path().parent / 'memcards'
    return ROOT / 'generated-memcards'


def prepare_memory_card(name, container=False):
    try:
        paths, created = ensure_account_cards(name, generated_card_directory(container))
    except (OSError, ValueError):
        raise ValueError('Account saved, but memory-card generation failed. Check the output directory and retry; existing cards were preserved.') from None
    return paths, created


def show_memory_cards(paths, created, say, container=False):
    if not paths:
        say('Memory-card generation skipped; use your existing or exported memory card.')
        return
    for path in paths:
        say(f'  Memory card: {path}')
    say('Memory card created.' if created else 'Existing memory card preserved.')
    say('Select this card, create the in-game network configuration, then use Go Online with the password above.')
    if container:
        say('Memory cards are stored in the persistent volume. Copy them from another terminal while the container is running:')
        for path in paths:
            say(f'  docker cp CONTAINER_NAME:"{path}" ./{path.name}')
        say('Replace CONTAINER_NAME with the container name shown by docker ps.')


def login_from_environment():
    """Non-interactive account setup for containers and scripted launches."""
    name = os.environ.get('OBWEB_USERNAME', '')
    transfer = os.environ.get('OBWEB_REO_CODE', '').strip()
    if not name:
        if transfer:
            raise ValueError('OBWEB_USERNAME is required when OBWEB_REO_CODE is set.')
        print('Account setup skipped. The bridge does not require account preparation.', flush=True)
        return
    if not NAME.fullmatch(name):
        raise ValueError('OBWEB_USERNAME must contain 1 to 15 letters or numbers.')
    if transfer:
        match = TRANSFER.fullmatch(transfer)
        if not match:
            raise ValueError('OBWEB_REO_CODE must be the complete REO1 transfer code from the website.')
        if match[1] != name:
            raise ValueError('OBWEB_REO_CODE belongs to a different username than OBWEB_USERNAME.')

    path = state_path()
    state = load_state(path)
    pending = state.setdefault('pending_memory_cards', {})
    new_account = not transfer and name not in state['identities']
    if transfer:
        pending.pop(name, None)
        token = match[2]
    else:
        # Keep a generated identity stable across container restarts.
        token = state['identities'].get(name) or secrets.token_hex(16)
        if new_account:
            pending[name] = True

    state['identities'][name] = token
    save_state(path, state)
    secret = credential(name, token)
    print('Outbreak Web login — account setup, separate from the WSS tunnel.', flush=True)
    print('Registering/checking the username with Outbreak Web…', flush=True)
    status = register(name, secret)
    if status == 409:
        if transfer:
            raise ValueError(f'Username "{name}" already exists, but the supplied REO code was not accepted. Check the code and username.')
        raise ValueError(f'Username "{name}" already exists. Set OBWEB_REO_CODE to the matching REO transfer code, or choose another username.')
    if not 200 <= status < 300:
        raise ValueError(f'The service rejected registration (HTTP {status}); the gateway was not started.')

    state['last_name'] = name
    save_state(path, state)
    card_paths, card_created = [], False
    if not transfer and pending.get(name, False):
        card_paths, card_created = prepare_memory_card(name, container=True)
        pending.pop(name, None)
        save_state(path, state)
    else:
        card_paths = existing_account_cards(name, generated_card_directory(container=True))
    print('Account accepted. Game login details:', flush=True)
    print(f'  Username: {name}', flush=True)
    print(f'  Password: {secret}', flush=True)
    print(f'  REO1 transfer code: REO1-{name}-{token}', flush=True)
    print('Use the username and password in the game. Save the REO1 code to import this account later.', flush=True)
    print('Keep these credentials and the container logs private.', flush=True)
    show_memory_cards(card_paths, card_created, lambda message: print(message, flush=True), container=True)


def account_action(ask):
    while True:
        choice = ask('[S] Skip account setup (default) / [N] New / [I] Import / [V] Saved account: ').lower()
        modes = {'': 'skip', 's': 'skip', 'skip': 'skip',
                 'n': 'n', 'new': 'n', 'i': 'i', 'import': 'i',
                 'v': 'saved', 'saved': 'saved'}
        if choice in modes:
            return modes[choice]


def main():
    require_regular_user()
    if os.environ.get('OBWEB_RUN_MODE') == 'container':
        if os.environ.get('OBWEB_REO_CODE') and not os.environ.get('OBWEB_USERNAME'):
            raise ValueError('OBWEB_USERNAME is required when OBWEB_REO_CODE is set.')
        login_from_environment()
        return
    # All interactive credentials stay in the local terminal, not shell stdout/logs.
    output_device = 'CONOUT$' if os.name == 'nt' else '/dev/tty'
    input_device = 'CONIN$' if os.name == 'nt' else '/dev/tty'
    with open(output_device, 'w') as tty, open(input_device, 'r') as tty_input:
        def say(text):
            tty.write(text + '\n'); tty.flush()
        def ask(text):
            tty.write(text); tty.flush()
            answer = tty_input.readline()
            if not answer:
                raise EOFError()
            return answer.strip()
        say('Outbreak Web account tools — optional, separate from the WSS tunnel.')
        choice = account_action(ask)
        if choice == 'skip':
            say('Account setup skipped. The bridge does not require account preparation.')
            return
        path = state_path()
        state = load_state(path)
        while True:
            mode = choice or account_action(ask)
            choice = None
            if mode == 'skip':
                say('Account setup skipped. The bridge does not require account preparation.')
                return
            previous = state.get('last_name', '')
            if mode == 'saved':
                if not previous or previous not in state['identities']:
                    say('No saved account selected. Create an account or import your REO1 code.')
                    continue
                name, token = previous, state['identities'][previous]
                say(f'Using saved account "{name}".')
                mode = 'y'

            if mode in ('i', 'import'):
                transfer = ask('Paste the complete REO1 transfer code: ')
                match = TRANSFER.fullmatch(transfer)
                if not match:
                    say('Code not recognized. Copy the complete REO1 transfer code from the website.')
                    continue
                name, token = match.groups()
                say(f'Importing account "{name}".')
            elif mode in ('n', 'new'):
                name = ask('Choose a username (1–15 letters or numbers): ')
                if not NAME.fullmatch(name):
                    say('Username must contain 1 to 15 letters or numbers, with no spaces.')
                    continue
                token = secrets.token_hex(16)
            elif not (previous and mode in ('', 'y', 'yes')):
                continue

            # Persist BEFORE the request: a timeout must not lose the identity.
            state['identities'][name] = token
            save_state(path, state)
            secret = credential(name, token)
            say('Registering/checking the username with Outbreak Web…')
            try:
                status = register(name, secret)
            except (OSError, ValueError, urllib.error.URLError) as error:
                say(f'Account setup failed ({type(error).__name__}). Retry or skip account setup to start the bridge.')
                continue
            if status == 409:
                say('Username already registered with a different credential. Choose another username or import your code.')
                # Keep the pending identity on disk; explicit import may replace it.
                if ask('Import your code for this username? [y/N]: ').lower() == 'y':
                    transfer = ask('Paste the complete REO1 transfer code: ')
                    match = TRANSFER.fullmatch(transfer)
                    if match and match[1] == name:
                        state['identities'][name] = match[2]
                        save_state(path, state)
                continue
            if not 200 <= status < 300:
                say(f'The service rejected registration (HTTP {status}). Retry or skip account setup to start the bridge.')
                continue
            state['last_name'] = name
            preferences = state.setdefault('memory_cards', {})
            if mode in ('i', 'import'):
                while True:
                    answer = ask('Create memory cards for this imported account? [y/N]: ').lower()
                    if answer in ('', 'n', 'no', 'y', 'yes'):
                        preferences[name] = answer in ('y', 'yes')
                        break
                    say('Choose y or n.')
            elif mode in ('n', 'new'):
                preferences[name] = True
            save_state(path, state)
            card_paths, card_created = [], False
            if preferences.get(name, True):
                card_paths, card_created = prepare_memory_card(name)
            say('Account accepted. Game login details:')
            say(f'  Username: {name}')
            say(f'  Password: {secret}')
            say(f'  REO1 transfer code: REO1-{name}-{token}')
            say('Use the username and password in the game. Save the REO1 code to import this account later.')
            say('Keep these credentials private; do not share screenshots of this screen.')
            show_memory_cards(card_paths, card_created, say)
            ask('Save these details, then press Enter to start the gateway:')
            return


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print('\nLogin cancelled; the gateway was not started.')
        raise SystemExit(1)
    except (OSError, ValueError, urllib.error.URLError) as error:
        # Exception messages from network libraries may contain URLs/data; only
        # locally constructed validation messages are safe to display.
        detail = str(error) if type(error) is ValueError else type(error).__name__
        print(f'Login setup failed: {detail}')
        raise SystemExit(1)
