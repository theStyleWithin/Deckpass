"""Where things are saved, and saving them without leaving half a file behind."""
import json
import os
import time
from pathlib import Path


def data_dir():
    if os.name == "nt" and not os.environ.get("XDG_DATA_HOME"):
        # the portable copy keeps its saves beside itself
        return Path(os.environ.get("DECKPASS_HOME")
                    or Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "Deckpass")
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "deckpass"


def read_json(path, default):
    try:
        value = json.loads(Path(path).read_text())
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError, RecursionError):
        return default


def read_kept(path, default):
    """read_json for things the player wrote or earned: a damaged file is set aside as .broken,
    so the next save does not write over it."""
    path = Path(path)
    try:
        value = json.loads(path.read_text())
        if isinstance(value, type(default)):
            return value
    except OSError:
        return default                  # missing, or busy for a moment: leave it be
    except (ValueError, RecursionError):
        pass
    try:
        os.replace(path, path.with_suffix(".broken"))
    except OSError:
        pass
    return default


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(json.dumps(value))
            f.flush()
            os.fsync(f.fileno())    # a power cut must not leave empty settings, with the locks gone
        replace(tmp, path)
    except OSError:
        discard(tmp)            # a full disk must not be left fuller by every try
        raise


def discard(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def replace(tmp, path):
    """os.replace, patient with Windows, which refuses while another program is reading the file."""
    for _ in range(20 if os.name == "nt" else 0):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            time.sleep(.01)
    os.replace(tmp, path)


def lock_file(lock, wait=False):
    """Lock an open file against other programs. OSError if it is taken and we are not waiting."""
    if os.name != "nt":
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        return
    import msvcrt
    lock.seek(0)
    while True:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            return
        except OSError:
            if not wait:
                raise
            time.sleep(.02)


def single_instance(folder, name):
    """Hold a lock file for as long as the program runs, or exit."""
    folder.mkdir(parents=True, exist_ok=True)
    lock = open(folder / name, "a")
    try:
        lock_file(lock)
    except OSError:
        lock.close()
        raise SystemExit("already running")
    return lock
