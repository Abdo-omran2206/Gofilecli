"""Windows Explorer right-click context menu integration (HKCU, no admin needed)."""
from __future__ import annotations

import os
import sys


_KEY_NAME = "GoFileCLI"
_MENU_TEXT = "Upload with GoFileCLI"


def is_context_menu_installed() -> bool:
    if os.name != "nt":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\*\shell\{_KEY_NAME}"):
            return True
    except OSError:
        return False


def install_context_menu() -> bool:
    """Register 'Upload with GoFileCLI' for files and folders under HKCU."""
    if os.name != "nt":
        return False
    import winreg

    cmd = f'"{sys.executable}" -m gofilecli upload "%1"'
    targets = [
        rf"Software\Classes\*\shell\{_KEY_NAME}",
        rf"Software\Classes\Directory\shell\{_KEY_NAME}",
    ]
    for base_path in targets:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base_path) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, _MENU_TEXT)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{base_path}\command") as cmd_key:
            winreg.SetValueEx(cmd_key, "", 0, winreg.REG_SZ, cmd)
    return True


def uninstall_context_menu() -> bool:
    """Remove 'Upload with GoFileCLI' from HKCU context menu."""
    if os.name != "nt":
        return False
    import winreg

    targets = [
        rf"Software\Classes\*\shell\{_KEY_NAME}\command",
        rf"Software\Classes\*\shell\{_KEY_NAME}",
        rf"Software\Classes\Directory\shell\{_KEY_NAME}\command",
        rf"Software\Classes\Directory\shell\{_KEY_NAME}",
    ]
    for path in targets:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        except OSError:
            pass
    return True
