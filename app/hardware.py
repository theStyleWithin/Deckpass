"""Which kind of machine this is and which system it runs, for your profile card.

Only these two words ever leave the device: a family from the list below, and the
system's name. No serial numbers, model codes or specs are read into the card.
"""
from pathlib import Path

DEVICES = ("Steam Deck", "Steam Machine", "Steam Frame", "ROG Ally", "Legion Go", "AYN Thor", "PC")
OS_MAX = 20
LEGION = ("83E1", "83L3", "83N0", "83N1", "83N6", "83Q2", "83Q3")     # Go, Go 2 and Go S


def _read(path):
    try:
        return Path(path).read_text(errors="replace").strip("\x00 \n")[:200]
    except OSError:
        return ""


def device(root="/"):
    root = Path(root)
    dmi = {name: _read(root / "sys/class/dmi/id" / name)
           for name in ("sys_vendor", "product_name", "product_version", "product_family", "board_name",
                        "board_vendor")}
    everything = " ".join(dmi.values()).lower()
    if dmi["sys_vendor"] == "Valve" and dmi["product_name"] in ("Jupiter", "Galileo"):
        return "Steam Deck"
    # Valve's codenames, as reported; neither has been checked on the real thing
    model = _read(root / "proc/device-tree/model").lower()      # ARM boards have no DMI
    valve = "valve" in (dmi["sys_vendor"] + dmi["board_vendor"]).lower() or "valve" in model \
        or "valve" in _read(root / "proc/device-tree/compatible").lower()
    named = everything + " " + model
    if "steam machine" in named or (valve and "fremont" in named):
        return "Steam Machine"
    if "steam frame" in named or (valve and "deckard" in named):
        return "Steam Frame"
    if "rog ally" in everything or "xbox ally" in everything or dmi["board_name"][:4] in ("RC71", "RC72", "RC73"):
        return "ROG Ally"
    if "legion go" in everything or (dmi["sys_vendor"].upper() == "LENOVO" and dmi["product_name"] in LEGION):
        return "Legion Go"
    if "ayn thor" in model:
        return "AYN Thor"
    return "PC"


def system(root="/"):
    """The system's name, such as SteamOS or Bazzite, without version numbers."""
    for path in ("etc/os-release", "usr/lib/os-release"):
        for line in _read(Path(root) / path).splitlines():
            if line.startswith("NAME="):
                name = line[5:].strip().strip("\"'")
                for tail in (" GNU/Linux", " Linux"):
                    name = name.removesuffix(tail)
                return "".join(c for c in name if c.isascii() and c.isprintable())[:OS_MAX] or "Linux"
    return "Linux"


def line(kind, name):
    return ", ".join(part for part in (kind, name) if part)
