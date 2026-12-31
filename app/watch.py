"""The game's one hook for Deckpass Maintenance, the separate research tool.

While that tool is running beside the game it listens on a socket in the data folder, and the cafe and the passing
helper tell it what passing is doing. With no tool running nothing is kept and nothing goes anywhere. The game writes
no record of its own, and the socket is local to this computer: it is not a network connection.
"""
import socket
import traceback

from store import data_dir
from version import version

MOST = 8000                     # bytes of one message


def place():
    return data_dir() / "watch.sock"


def on():
    """Is the tool there? (It takes its socket away when it closes.)"""
    return hasattr(socket, "AF_UNIX") and place().exists()


def say(source, message):
    """Tell the tool, if it is listening. It must never be the thing that breaks."""
    try:
        if not on():
            return
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as out:
            out.setblocking(False)
            out.sendto(f"{source}\t{message}".encode("utf-8", "replace")[:MOST], str(place()))
    except OSError:
        pass                    # nobody there after all, or too busy: passing does not wait for it


def hello():
    return f"DECKPASS {version()}"


def crash(source):
    say(source, "CRASH\n" + traceback.format_exc())
