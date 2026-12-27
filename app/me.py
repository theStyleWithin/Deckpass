"""Your own profile: what setup saves."""
import hashlib
import json
import os
import secrets
from pathlib import Path

import pygame

PICTURE = 96            # pixels; the only copy of your picture that is kept
NAME_MAX, STATUS_MAX = 16, 24
KINDS = ("png", "jpg", "jpeg", "bmp")


def blank():
    return {"version": 1, "done": False, "name": "", "status": "", "picture": "pet",
            "shared": [], "favorites": [], "child": False, "pin": None, "passing": True}


class Me:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.folder / "profile.json"
        self.data = blank()
        try:
            saved = json.loads(self.path.read_text())
            if saved.get("version") == 1:
                self.data.update(saved)
        except (OSError, ValueError, AttributeError, TypeError):
            pass

    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data))
        os.replace(tmp, self.path)

    def set_pin(self, pin):
        salt = secrets.token_hex(8)
        self.data["pin"] = [salt, self._hash(pin, salt)]

    def check_pin(self, pin):
        if not self.data["pin"]:
            return True
        salt, digest = self.data["pin"]
        return secrets.compare_digest(self._hash(pin, salt), digest)

    @staticmethod
    def _hash(pin, salt):
        return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex()

    def use_picture(self, source):
        """Make a small square copy. Re-saving the pixels drops location data."""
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
    for top in (home / "Pictures", home / "Downloads"):
        for folder, names, files in os.walk(top):
            names[:] = sorted(n for n in names if not n.startswith("."))
            if len(Path(folder).relative_to(top).parts) >= 2:
                names[:] = []
            found += [Path(folder) / f for f in sorted(files)
                      if f.lower().rsplit(".", 1)[-1] in KINDS]
            if len(found) >= limit:
                return found[:limit]
    return found
