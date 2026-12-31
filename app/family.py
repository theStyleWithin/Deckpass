"""Family profiles: each has its own save, and a parent or guardian is in charge.

The first profile lives in the data folder itself, so a save from before
profiles carries straight on. Others live under profiles/. Everything here
stays on this device.
"""
import json
import shutil
from pathlib import Path

from me import Me
from store import read_json, write_json

MAIN = "main"
LIMIT = 6               # profiles on one device


def folder_of(root, pid):
    return Path(root) if pid == MAIN else Path(root) / "profiles" / pid


def load(root):
    """The profiles there are, and whose was opened last."""
    saved = read_json(Path(root) / "family.json", {})
    listed = saved.get("profiles") if isinstance(saved.get("profiles"), list) else []
    ids = [MAIN]
    for pid in listed:
        if (isinstance(pid, str) and pid[:1] == "p" and pid[1:].isdigit() and pid not in ids
                and folder_of(root, pid).is_dir()):
            ids.append(pid)
    active = saved.get("active")
    return {"profiles": ids, "active": active if active in ids else MAIN}


def profiles(root):
    return load(root)["profiles"]


def active_folder(root):
    return folder_of(root, load(root)["active"])


def set_active(root, pid):
    family = load(root)
    family["active"] = pid
    try:
        write_json(Path(root) / "family.json", family)
    except OSError:             # a full disk must not stop anyone playing
        pass


def members(root):
    return [(pid, Me(folder_of(root, pid), tries=root)) for pid in profiles(root)]


def parent_pins(root):
    return [me.data["pin"] for _, me in members(root) if me.data["role"] == "parent" and me.data["pin"]]


def children(root):
    return [(pid, me) for pid, me in members(root) if me.data["role"] == "child"]


def inherit(root, me):
    """What any parent has blocked is blocked for every child too."""
    if me.data["role"] != "child":
        return
    parents = [other for _, other in members(root) if other.data["role"] == "parent"]
    me.parent_blocks = {b["id"] for p in parents for b in p.data["blocked"]}
    me.parent_games = [g for p in parents for g in p.data["blocked_games"]]


def open_me(root, pid):
    """A profile. A child's PIN is any parent's PIN."""
    me = Me(folder_of(root, pid), tries=root)
    if me.data["role"] == "child":
        me.guardians = parent_pins(root)
        if me.guardians:
            me.data["pin"] = me.guardians[0]
        inherit(root, me)
    return me


def locked(root, pid):
    """Does opening this profile take a PIN?"""
    if len(profiles(root)) < 2:
        return False
    me = Me(folder_of(root, pid))
    if me.data["role"] == "child":
        return False
    return bool(me.data["pin"] or parent_pins(root))


def lock_for(root, pid):
    """What checks the PIN at a locked profile. Never saved.

    A parent's profile takes that parent's own PIN. Another adult's takes theirs
    or any parent's, so a child cannot walk in through a profile without one.
    """
    me = Me(folder_of(root, pid), tries=root)
    if me.data["role"] != "parent":
        own = [me.data["pin"]] if me.data["pin"] else []
        me.guardians = own + parent_pins(root)
        me.data["pin"] = me.guardians[0] if me.guardians else None
    return me


def gatekeeper(root):
    """Checks for any parent's PIN, to leave a child's cafe. Never saved."""
    me = Me(root, tries=root)
    me.guardians = parent_pins(root)
    me.data["pin"] = me.guardians[0] if me.guardians else None
    return me


def add(root):
    """Make room for a new profile and return its id, or None when full."""
    family = load(root)
    if len(family["profiles"]) >= LIMIT:
        return None
    n = 2
    while f"p{n}" in family["profiles"] or folder_of(root, f"p{n}").exists():
        n += 1
    family["profiles"].append(f"p{n}")
    try:
        folder_of(root, f"p{n}").mkdir(parents=True)
        write_json(Path(root) / "family.json", family)
    except OSError:
        return None
    return f"p{n}"


def new_child(root, pid):
    """Set a fresh profile up as a child's: child mode on, strictest settings."""
    from me import STRICT
    me = Me(folder_of(root, pid))
    me.data.update({name: True for name in STRICT})
    me.data.update(role="child", child=True, pin=parent_pins(root)[0])
    me.save()


def remove(root, pid):
    """Delete a profile and everything in it. The first profile stays."""
    if pid == MAIN:
        return
    family = load(root)
    family["profiles"] = [p for p in family["profiles"] if p != pid]
    if family["active"] == pid:
        family["active"] = MAIN
    write_json(Path(root) / "family.json", family)
    shutil.rmtree(folder_of(root, pid), ignore_errors=True)


def tidy(root):
    """Drop profiles whose setup was never finished."""
    for pid, me in members(root):
        if pid != MAIN and not me.data["done"] and never_set_up(folder_of(root, pid)):
            remove(root, pid)


NEW = "new"          # a marker left in a profile the menu has only just made


def never_set_up(folder):
    """Nothing to lose: no profile and nothing saved, or one that says setup was not finished and is
    either marked brand new or has nothing saved. A file that cannot be read, or is from a newer
    version, is kept."""
    folder = Path(folder)
    saved_things = any((folder / name).exists() for name in ("cafe.json", "guests.json", "journal.json"))
    try:
        saved = json.loads((folder / "profile.json").read_text())
    except FileNotFoundError:       # no profile, but somebody's cafe or book is still worth keeping
        return not saved_things
    except (OSError, ValueError, RecursionError):
        return False
    return (isinstance(saved, dict) and saved.get("version") == 1 and saved.get("done") is False
            and ((folder / NEW).exists() or not saved_things))
