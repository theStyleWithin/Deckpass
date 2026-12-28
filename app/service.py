"""Keeps the passing helper running in the background, as your user, without root."""
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

NAME = "deckpass-passing.service"
_child = None
_wanted, _worker, _lock = None, None, threading.Lock()


def command():
    image = os.environ.get("APPIMAGE") or os.environ.get("DECKPASS_EXE")
    if image:
        return [image, "--passing"]
    return [sys.executable, str(Path(__file__).resolve().parent / "passing.py")]


def unit_text(cmd, version):
    quoted = " ".join('"%s"' % c.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") for c in cmd)
    return ("[Unit]\nDescription=Deckpass passing\n\n[Service]\n"
            f"Environment=DECKPASS_VERSION={version}\nExecStart={quoted}\n"
            "Restart=on-failure\nRestartSec=10\nNice=10\n\n[Install]\nWantedBy=default.target\n")


def systemctl(*args):
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, timeout=20).returncode == 0


def sync(enabled):
    """Make the helper run (or not). Falls back to running only while the app is open."""
    global _child
    if os.environ.get("DECKPASS_NO_SERVICE"):
        return "test"
    if os.name == "nt":
        import winstart
        try:
            return winstart.sync(enabled, command())
        except OSError:
            return "unavailable"
    try:
        unit = Path.home() / ".config/systemd/user" / NAME
        if shutil.which("systemctl") and systemctl("show-environment"):
            if not enabled:
                if unit.exists():
                    systemctl("disable", "--now", NAME)
                return "off"
            cmd = command()
            text = unit_text(cmd, int(os.path.getmtime(cmd[0] if len(cmd) == 2 and cmd[1] == "--passing" else cmd[1])))
            changed = not unit.exists() or unit.read_text() != text
            if changed:
                unit.parent.mkdir(parents=True, exist_ok=True)
                unit.write_text(text)
                systemctl("daemon-reload")
            systemctl("enable", NAME)
            if systemctl("restart" if changed else "start", NAME):
                return "background"
        if enabled and (_child is None or _child.poll() is not None):
            _child = subprocess.Popen(command())
        elif not enabled:
            stop_child()
        return "while open" if enabled else "off"
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def request(enabled):
    """sync() off the main thread: asking systemd can take a second, and the cafe should not wait."""
    global _wanted, _worker

    def work():
        global _wanted, _worker
        while True:
            with _lock:
                if _wanted is None:
                    _worker = None
                    return
                now, _wanted = _wanted, None
            sync(now)           # only ever one at a time, and the latest wish wins

    with _lock:
        _wanted = enabled
        if _worker is None:
            _worker = threading.Thread(target=work)
            _worker.start()


def settle():
    """Wait for the last request to be carried out."""
    worker = _worker
    if worker:
        worker.join(timeout=30)


def stop_child():
    global _child
    settle()
    if os.name == "nt" and not os.environ.get("DECKPASS_NO_SERVICE"):
        import winstart
        if winstart.portable() and winstart.running():
            winstart.ask_to_quit()          # the portable copy leaves nothing behind
    if _child and _child.poll() is None:
        _child.terminate()
    _child = None
