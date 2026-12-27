"""Names of installed Steam games, read from Steam's own files. Nothing is copied."""
import re
from pathlib import Path

NOT_GAMES = ("Proton", "Steam Linux Runtime", "Steamworks")


def pairs(text, key):
    return re.findall(r'"%s"\s+"((?:[^"\\]|\\.)*)"' % key, text)


def installed(home=None):
    """[(app id, name)] sorted by name, from every Steam library folder."""
    home = Path(home or Path.home())
    libraries = set()
    for root in (home / ".local/share/Steam", home / ".steam/steam",
                 home / ".var/app/com.valvesoftware.Steam/.local/share/Steam"):
        if (root / "steamapps").is_dir():
            libraries.add((root / "steamapps").resolve())
            try:
                listing = (root / "steamapps/libraryfolders.vdf").read_text(errors="replace")
            except OSError:
                continue
            for path in pairs(listing, "path"):
                extra = Path(path.replace("\\\\", "\\")) / "steamapps"
                if extra.is_dir():
                    libraries.add(extra.resolve())
    found = {}
    for library in libraries:
        for manifest in library.glob("appmanifest_*.acf"):
            try:
                body = manifest.read_text(errors="replace")
            except OSError:
                continue
            ids, names = pairs(body, "appid"), pairs(body, "name")
            if ids and names and not names[0].startswith(NOT_GAMES):
                found[ids[0]] = names[0]
    return sorted(found.items(), key=lambda g: g[1].lower())
