"""Where things are saved, and saving them without leaving half a file behind."""
import json
import os
from pathlib import Path


def data_dir():
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "deckpass"


def read_json(path, default):
    try:
        value = json.loads(Path(path).read_text())
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError, RecursionError):
        return default


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "w") as f:
        f.write(json.dumps(value))
        f.flush()
        os.fsync(f.fileno())    # a power cut must not leave empty settings, with the locks gone
    os.replace(tmp, path)


def single_instance(folder, name):
    """Hold a lock file for as long as the program runs, or exit."""
    import fcntl
    folder.mkdir(parents=True, exist_ok=True)
    lock = open(folder / name, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        raise SystemExit("already running")
    return lock
