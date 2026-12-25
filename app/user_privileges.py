"""Keep user-owned files separate from the privileged network process."""
import os
import sys


def is_elevated():
    if sys.platform == 'win32':
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    return hasattr(os, 'geteuid') and os.geteuid() == 0


def require_regular_user():
    if is_elevated():
        raise ValueError('Run the Bridge as a regular user. Only the network process needs administrator approval.')
