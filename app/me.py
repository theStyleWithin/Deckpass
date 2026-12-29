"""Your own profile: what setup saves."""
import hashlib
import json
import os
import secrets
import time
from pathlib import Path

from store import read_json, write_json

PICTURE = 96            # pixels; the only copy of your picture that is kept
NAME_MAX, STATUS_MAX = 16, 24
CAFE_MAX, CAFE_NAME = 20, "Cafe Deckadia"
KINDS = ("png", "jpg", "jpeg", "bmp")
# settings child mode forces on
STRICT = ("blurred", "hide_status", "hide_names", "lock_sharing", "approve", "hide_machine")
TRIES, WAIT = 5, 30     # wrong PINs before a pause, and its length in seconds
BLOCKED_GAMES = 500


def game_key(name):
    """A game's name without capitals, spaces or punctuation, so small differences still match."""
    return "".join(c for c in name.casefold() if c.isalnum()) or name.casefold().strip()


def blank():
    return {"version": 1, "done": False, "name": "", "status": "", "cafe": "", "device": True, "os": True, "hide_machine": False, "picture": "pet",
            "shared": [], "favorites": [], "child": False, "pin": None, "blurred": False, "hide_status": False,
            "hide_names": False, "lock_sharing": True, "approve": False,
            "passing": "always", "hours": [15, 19], "blocked": [], "blocked_games": [], "before_child": {}, "role": "adult", "avatar": {}, "hide_parent": False, "simulated": False, "share_cafe": False, "share_record": False, "share_pots": False, "cheats_ok": False, "punch_ok": False,
            "rough": True}       # punching, lifting, throwing and smashing: anyone may switch it off


class Me:
    def __init__(self, folder, tries=None):
        self.folder = Path(folder)
        self.guardians = []             # parents' PINs, which open a child's settings
        self.parent_blocks, self.parent_games = set(), []   # apply to a child, never saved as theirs
        self.tries = Path(tries or folder) / "pin-tries.json"
        self.path = self.folder / "profile.json"
        self.data = blank()
        try:
            saved = json.loads(self.path.read_text())
            if saved.get("version") == 1:
                # only fields of the right kind, so a damaged file cannot break the app
                for key, fallback in blank().items():
                    value = saved.get(key, fallback)
                    if type(value) is type(fallback) or (key == "pin" and isinstance(value, list)
                                                        and len(value) == 2) or (key == "passing" and isinstance(value, bool)):
                        self.data[key] = value
        except (OSError, ValueError, AttributeError, TypeError, RecursionError):
            pass
        if isinstance(self.data["passing"], bool):       # older saves
            self.data["passing"] = "always" if self.data["passing"] else "off"
        if self.data["passing"] not in ("always", "hours", "off"):
            self.data["passing"] = "off"
        hours = self.data["hours"]
        if len(hours) != 2 or not all(isinstance(h, int) and 0 <= h < 24 for h in hours):
            self.data["hours"] = [15, 19]
        self.data["blocked"] = [b for b in self.data["blocked"] if isinstance(b, dict)
                                and isinstance(b.get("id"), str) and isinstance(b.get("name"), str)]
        self.data["blocked_games"] = [g for g in self.data["blocked_games"] if isinstance(g, str)][-BLOCKED_GAMES:]
        if self.data["role"] not in ("adult", "parent", "child"):
            self.data["role"] = "adult"
        self._drop_empty_parent()
        self.data["cafe"] = "".join(c for c in self.data["cafe"] if c.isprintable())[:CAFE_MAX]
        # wrong guesses are kept on disk, so restarting the game does not buy more
        tries = read_json(self.tries, {})
        wrong, until = tries.get("wrong"), tries.get("until")
        self.wrong = wrong if isinstance(wrong, int) else 0
        self.wait_until = until if isinstance(until, (int, float)) else 0.0

    def cafe_name(self):
        return self.data["cafe"].strip() or CAFE_NAME

    def says(self, part):
        """May your card say this? part is "device" or "os"; a parent's lock wins."""
        return self.data[part] and not self.rule("hide_machine")

    def game_blocked(self, name):
        key = game_key(name)
        return any(game_key(g) == key for g in self.data["blocked_games"] + self.parent_games)

    def blocked_ids(self):
        """Everyone turned away here: your own list, and a child's parents' lists."""
        return {b["id"] for b in self.data["blocked"]} | self.parent_blocks

    def block_game(self, name):
        if not self.game_blocked(name):
            self.data["blocked_games"] = (self.data["blocked_games"] + [name])[-BLOCKED_GAMES:]

    def _drop_empty_parent(self):
        """A parent is only a parent once there is a PIN to lock things with."""
        if self.data["role"] == "parent" and not self.data["pin"]:
            self.data["role"] = "adult"

    def save(self):
        self._drop_empty_parent()
        self.folder.mkdir(parents=True, exist_ok=True)
        write_json(self.path, self.data)
        (self.folder / "card.dirty").touch()

    def rule(self, name):
        """Is this safety setting in force?"""
        return self.data["child"] or self.data[name]

    def passing_allowed(self, hour):
        """For the passing helper, once there is one."""
        mode, (start, end) = self.data["passing"], self.data["hours"]
        if mode != "hours":
            return mode == "always"
        return start <= hour < end if start < end else hour >= start or hour < end

    def waiting(self):
        # never longer than one pause, even if the clock was changed
        return min(WAIT, max(0, int(self.wait_until - time.time() + 0.999)))

    def try_pin(self, pin):
        """check_pin with a pause after several wrong guesses."""
        if self.waiting():
            return False
        right = self.check_pin(pin)
        self.wrong = 0 if right else self.wrong + 1
        if self.wrong >= TRIES:
            self.wrong, self.wait_until = 0, time.time() + WAIT
        try:
            write_json(self.tries, {"wrong": self.wrong, "until": self.wait_until})
        except OSError:
            pass
        return right

    def set_pin(self, pin):
        salt = secrets.token_hex(8)
        self.data["pin"] = [salt, self._hash(pin, salt)]

    def check_pin(self, pin):
        pins = self.guardians or ([self.data["pin"]] if self.data["pin"] else [])
        if not pins:
            return True
        return any(secrets.compare_digest(self._hash(pin, salt), digest) for salt, digest in pins)

    @staticmethod
    def _hash(pin, salt):
        return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex()

    def use_picture(self, source):
        """Make a small square copy. Re-saving the pixels drops location data."""
        import pygame
        image = pygame.image.load(str(source))
        side = min(image.get_size())
        square = image.subsurface(((image.get_width() - side) // 2,
                                   (image.get_height() - side) // 2, side, side))
        small = pygame.Surface((PICTURE, PICTURE))
        small.blit(pygame.transform.smoothscale(square.convert(24), (PICTURE, PICTURE)), (0, 0))
        self.folder.mkdir(parents=True, exist_ok=True)
        pygame.image.save(small, str(self.folder / "picture.png"))
        self.data["picture"] = "own"


def find_pictures(home=None, limit=200):
    home = Path(home or Path.home())
    found = []
    tops = [home / "Pictures", home / "Downloads"] + ([home / "OneDrive/Pictures"] if os.name == "nt" else [])
    for top in tops:
        for folder, names, files in os.walk(top):
            names[:] = sorted(n for n in names if not n.startswith("."))
            if len(Path(folder).relative_to(top).parts) >= 2:
                names[:] = []
            found += [Path(folder) / f for f in sorted(files)
                      if f.lower().rsplit(".", 1)[-1] in KINDS]
            if len(found) >= limit:
                return found[:limit]
    return found
