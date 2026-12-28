"""Keeps the passing helper running on Windows, as your user, without administrator rights.

Installed, it starts with Windows while passing is on (the usual "Run" entry). The portable copy
leaves no trace in Windows: its helper runs only while the cafe is open.
"""
import os
import subprocess
import time

from store import data_dir, single_instance

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "Deckpass"
# no console, not tied to the cafe's life, and politely behind your game
FLAGS = 0x00000008 | 0x00000200 | 0x00004000


def portable():
    return os.environ.get("DECKPASS_PORTABLE") == "1"


def remember(command):
    """Start with Windows, or stop doing so (command None)."""
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if command:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, NAME)
            except FileNotFoundError:
                pass


def running():
    try:
        single_instance(data_dir(), "helper.lock").close()
        return False
    except SystemExit:
        return True


def ask_to_quit():
    data_dir().mkdir(parents=True, exist_ok=True)
    (data_dir() / "helper.quit").touch()


def sync(enabled, command):
    if not portable():
        remember(subprocess.list2cmdline(command) if enabled else None)
    if not enabled:
        if running():
            ask_to_quit()
        return "off"
    (data_dir() / "helper.quit").unlink(missing_ok=True)
    if not running():
        subprocess.Popen(command, creationflags=FLAGS, close_fds=True)
        time.sleep(.2)
    return "while open" if portable() else "background"
