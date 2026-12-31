"""Export and import profiles, as one file. Children's profiles are never part of it.

A backup holds the profile's signing key, which is what makes you the same visitor in other
people's cafes, and its guest book. It is as private as the device it came from.
"""
import json
import os
import re
import time
import zipfile
from pathlib import Path

import family
import journal
from me import Me
from store import write_json, replace

SUFFIX = ".deckpass"
NAMES = re.compile(r"(main|p[0-9]{1,3})/(profile\.json|plans\.json|journal\.json|journal/[0-9a-f]{16}\.png|cafe\.json|guests\.json|key|card\.jpg|picture\.png"
                   r"|pictures/[0-9a-f]{16}\.jpg)")
PARTS = ("journal.json", "plans.json", "profile.json", "cafe.json", "guests.json", "key", "card.jpg", "picture.png")
MOST_FILES, MOST_ONE, MOST_ALL = 4000, 4_000_000, 60_000_000
SHOT_ROOM = 40_000_000          # journal screenshots that fit in one file, the newest first


def is_child(me):
    return me.data.get("role") == "child" or bool(me.data.get("child"))


def folder_for_files(home=None):
    """Where backups are written: Downloads, or your home folder."""
    home = Path(home or Path.home())
    return home / "Downloads" if (home / "Downloads").is_dir() else home


def found(home=None):
    """Backups that could be imported, newest first."""
    home = Path(home or Path.home())
    files = [p for folder in (home / "Downloads", home) for p in folder.glob(f"*{SUFFIX}") if p.is_file()]
    return sorted(files, key=lambda p: -p.stat().st_mtime)


def exportable(root, current, everyone):
    """(profiles that go in, how many adults are left out because their own PIN guards them)."""
    chosen, locked = [], 0
    for pid, me in family.members(root):
        if is_child(me) or not me.data["done"] or not (everyone or pid == current):
            continue
        if pid != current and me.data["pin"]:
            locked += 1
        else:
            chosen.append(pid)
    return chosen, locked


def export(root, pids, folder):
    """Write the chosen profiles to a new file and return it."""
    stamp = time.strftime("%Y-%m-%d-%H%M%S")
    path = Path(folder) / f"deckpass-backup-{stamp}{SUFFIX}"
    room = SHOT_ROOM
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600), "wb") as handle:
        with zipfile.ZipFile(handle, "w", zipfile.ZIP_DEFLATED) as out:
            for pid in pids:
                if is_child(Me(family.folder_of(root, pid))):     # checked again, at the last moment
                    continue
                source = family.folder_of(root, pid)
                files = [source / part for part in PARTS] + sorted((source / "pictures").glob("*.jpg"))
                for e in journal.load(source):
                    shot = journal.shot_path(source, e["shot"])
                    if e["shot"] and shot.is_file() and shot.stat().st_size <= min(room, MOST_ONE):
                        room -= shot.stat().st_size
                        files.append(shot)
                for file in files:
                    name = f"{pid}/{file.relative_to(source).as_posix()}"
                    if file.is_file() and not file.is_symlink() and NAMES.fullmatch(name):
                        out.write(file, name)
    return path


def read(path):
    """{profile in the file: {file name: bytes}}, adults only. ValueError if it is not a backup."""
    profiles = {}
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > MOST_FILES or sum(e.file_size for e in entries) > MOST_ALL:
                raise ValueError("too large")
            for entry in entries:
                match = NAMES.fullmatch(entry.filename)     # anything else in there is ignored
                if match and entry.file_size <= MOST_ONE:
                    profiles.setdefault(match[1], {})[match[2]] = archive.read(entry)
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as e:
        raise ValueError(f"not a backup: {e}") from e
    good = {}
    for pid, files in profiles.items():
        try:
            data = json.loads(files["profile.json"])
            fine = (data["version"] == 1 and data["done"] is True and data.get("role") in ("adult", "parent")
                    and not data.get("child") and len(files.get("key", b"")) == 32)
        except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, AttributeError):
            continue
        if fine:
            name = data.get("name") if isinstance(data.get("name"), str) else ""
            good[pid] = {"files": files, "name": name[:16], "role": data["role"]}
    if not good:
        raise ValueError("no profiles in it")
    return good


def plan(root, current, incoming):
    """Where each profile would go: [(from, to, what)]. what: add, replace, locked or full."""
    here = family.members(root)
    keys = {}
    for pid, _ in here:
        try:
            keys[(family.folder_of(root, pid) / "key").read_bytes()] = pid
        except OSError:
            pass
    empty = [pid for pid, me in here if pid == family.MAIN and not me.data["done"]]
    room = family.LIMIT - len(here)
    steps = []
    for source, profile in incoming.items():
        match = keys.get(profile["files"]["key"])
        if match:
            me = Me(family.folder_of(root, match))
            if is_child(me) or (match != current and me.data["pin"]):
                steps.append((source, match, "locked"))
            else:
                steps.append((source, match, "replace"))
        elif empty:
            steps.append((source, empty.pop(), "add"))
        elif room > 0:
            room -= 1
            steps.append((source, None, "add"))
        else:
            steps.append((source, None, "full"))
    return steps


def restore(root, current, incoming):
    """Do what plan() says. Returns how many profiles were brought in."""
    count = 0
    for source, target, what in plan(root, current, incoming):
        if what not in ("add", "replace"):
            continue
        target = target or family.add(root)
        if not target:
            continue
        folder = family.folder_of(root, target)
        folder.mkdir(parents=True, exist_ok=True)
        parts = [p for p in PARTS if p != "journal.json" or p in incoming[source]["files"]]    # an older backup
        fresh = []                      # written beside the old ones first: a full disk must not cost a profile
        try:
            for name, data in incoming[source]["files"].items():
                file = folder / name
                file.parent.mkdir(parents=True, exist_ok=True)
                new = file.with_name(f".{file.name}.new")
                fresh.append((new, file))
                if name == "key":
                    new.touch(mode=0o600)
                new.write_bytes(data)
        except OSError:
            for new, _ in fresh:
                new.unlink(missing_ok=True)
            raise
        keep = {file for _, file in fresh}
        for old in [folder / part for part in parts] + list((folder / "pictures").glob("*.jpg")):
            if old not in keep:
                old.unlink(missing_ok=True)
        for new, file in fresh:
            replace(new, file)
        (folder / "card.dirty").touch()
        count += 1
    if count:
        write_json(Path(root) / "imported.json", {"profiles": count})
    return count
