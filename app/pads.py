"""Which controller is in use, and what its buttons are called."""
import glob
from pathlib import Path

# names by physical position: bottom, right, left, top
LABELS = {
    "deck": ("A", "B", "X", "Y", "L1", "R1"),
    "xbox": ("A", "B", "X", "Y", "LB", "RB"),
    "playstation": ("CROSS", "CIRCLE", "SQUARE", "TRIANGLE", "L1", "R1"),
    "nintendo": ("B", "A", "Y", "X", "L", "R"),
    "keyboard": ("ENTER", "ESC", "X", "Y", "Q", "E"),
}
TITLES = {"auto": "AUTO", "deck": "STEAM DECK", "xbox": "XBOX",
          "playstation": "PLAYSTATION", "nintendo": "NINTENDO", "keyboard": "KEYBOARD"}


def on_steam_deck(dmi="/sys/class/dmi/id/product_name"):
    try:
        return Path(dmi).read_text().strip() in ("Jupiter", "Galileo")
    except OSError:
        return False


def docked(pattern="/sys/class/drm/card*-*/status"):
    """A screen other than the built-in one is connected."""
    for status in glob.glob(pattern):
        if "eDP" not in status:
            try:
                if Path(status).read_text().strip() == "connected":
                    return True
            except OSError:
                pass
    return False


def kind_from_name(name):
    n = name.lower()
    if "steam deck" in n or "steam virtual" in n:
        return "deck"
    if any(k in n for k in ("playstation", "ps3", "ps4", "ps5", "dualsense", "dualshock")):
        return "playstation"
    if any(k in n for k in ("nintendo", "switch", "joy-con")):
        return "nintendo"
    return "xbox"


def choose(setting, is_deck, is_docked, pad_names, last_used):
    """The controller type whose button names are shown.

    On a Steam Deck that is not docked it is always the Deck. Otherwise it is
    the controller used last (an external one when docked on a Deck).
    """
    if setting != "auto":
        return setting
    if is_deck and not is_docked:
        return "deck"
    if last_used == "keyboard":
        return "keyboard"
    if last_used:
        kind = kind_from_name(last_used)
    else:
        kinds = [kind_from_name(n) for n in pad_names]
        external = [k for k in kinds if k != "deck"]
        kind = external[0] if external else (kinds[0] if kinds else None)
    if kind is None:
        return "deck" if is_deck else "keyboard"
    return kind
