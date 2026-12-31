"""Which controller is in use, and what its buttons are called."""
import glob
import os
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


# what is printed on the START button
START = {"nintendo": "PLUS", "playstation": "OPTIONS", "deck": "MENU"}

# the buttons you may move about, by where they sit: (name, what it does in the game)
BUTTONS = ("a", "b", "x", "y", "l", "r", "start")
ACTIONS = ("CONFIRM / JUMP", "BACK", "USE / PUNCH", "CAMERA / PAINT", "PREVIOUS", "NEXT", "CUSTOM / DONE")
LAYOUTS = {"auto": "LIKE ITSELF", "nintendo": "NINTENDO", "xbox": "XBOX"}


def nintendo_like(layout, kind):
    """Does confirm sit on the right? Chosen by you, or else by the controller in your hands."""
    return layout == "nintendo" or layout == "auto" and kind == "nintendo"


def swapped(button, nintendo):
    return {"a": "b", "b": "a"}.get(button, button) if nintendo else button


def action_of(button, binds, nintendo):
    """What the button in this place does."""
    return swapped(binds.get(button, button), nintendo)


def place_of(action, binds, nintendo):
    """Where the button for this sits."""
    wanted = swapped(action, nintendo)
    return next(b for b in BUTTONS if binds.get(b, b) == wanted) if wanted in BUTTONS else action


def rebind(binds, action, button, nintendo):
    """This button now does that. The one that did takes over its old job, so nothing is left without."""
    old = place_of(action, binds, nintendo)
    moved = dict(binds)
    moved[old], moved[button] = binds.get(button, button), binds.get(old, old)
    return {k: v for k, v in moved.items() if k != v}


def valid_binds(binds):
    """A saved mapping, only if every button still has exactly one job."""
    if not isinstance(binds, dict) or not all(k in BUTTONS and v in BUTTONS for k, v in binds.items()):
        return {}
    return binds if sorted(binds.get(b, b) for b in BUTTONS) == sorted(BUTTONS) else {}


def on_steam_deck(dmi="/sys/class/dmi/id/product_name"):
    if os.name == "nt":             # a Deck running Windows
        import hardware
        return hardware.device() == "Steam Deck"
    try:
        return Path(dmi).read_text().strip() in ("Jupiter", "Galileo")
    except OSError:
        return False


# how a built-in screen is wired: laptops and x86 handhelds use eDP, ARM handhelds DSI
BUILT_IN = ("eDP", "DSI", "LVDS")


def docked(pattern="/sys/class/drm/card*-*/status"):
    """A screen other than the built-in one is connected."""
    for status in glob.glob(pattern):
        connector = Path(status).parent.name.split("-", 1)[-1]
        if not connector.startswith(BUILT_IN + ("Writeback",)):
            try:
                if Path(status).read_text().strip() == "connected":
                    return True
            except OSError:
                pass
    return False


def kind_from_name(name):
    n = name.lower()
    # Valve's new Steam Controller has the Deck's button names too
    if "steam deck" in n or "steam virtual" in n or "steam controller" in n:
        return "deck"
    if any(k in n for k in ("playstation", "ps3", "ps4", "ps5", "dualsense", "dualshock")):
        return "playstation"
    # what Linux itself calls Sony's pads, when SDL has no better name (in full: Xbox's are "wireless" too)
    if n in ("wireless controller", "sony interactive entertainment wireless controller"):
        return "playstation"
    if any(k in n for k in ("nintendo", "switch", "joy-con")):
        return "nintendo"
    return "xbox"


def choose(setting, is_deck, is_docked, pad_names, last_used, handheld=False):
    """The controller type whose button names are shown.

    On a Steam Deck that is not docked it is the Deck, unless a PlayStation or Nintendo pad was used. Other handhelds
    (handheld=True) not docked have Xbox-style names. Otherwise it is the
    controller used last (an external one when docked).
    """
    if setting != "auto":
        return setting
    if is_deck and last_used and last_used != "keyboard" and kind_from_name(last_used) in ("playstation", "nintendo"):
        return kind_from_name(last_used)        # a paired pad that could not be Steam's own gets its own names
    if is_deck and not is_docked:
        return "deck"
    if handheld and not is_docked:
        return "xbox"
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
