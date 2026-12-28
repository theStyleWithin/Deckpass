"""ADD TO STEAM: put the AppImage in your Steam library as a non-Steam game.

Asks Steam the way SteamOS's own steamos-add-to-steam does, so nothing of Steam's is
edited by us. Steam does not answer, so we can only say that we asked.
"""
import os
import shutil
import subprocess
import urllib.parse
from pathlib import Path

MARKER = Path("/tmp/addnonsteamgamefile")     # Steam looks for this before it accepts the link


def image():
    return os.environ.get("APPIMAGE")


def offered():
    """Only the AppImage can be added, and not when Steam is what started us."""
    return bool(image()) and not any(os.environ.get(k, "0") != "0" for k in ("SteamAppId", "SteamGameId"))


def desktop_entry(path, icon):
    quoted = str(path)
    for char in ("\\", '"', "`", "$"):
        quoted = quoted.replace(char, "\\" + char)
    quoted = quoted.replace("\\", "\\\\").replace("%", "%%")
    return ("[Desktop Entry]\nType=Application\nName=Deckpass\n"
            f'Exec="{quoted}"\nIcon={icon}\nCategories=Game;\nTerminal=false\n')


def add(home=None, marker=MARKER):
    """Returns "sent", "no steam" or "failed"."""
    home = Path(home or Path.home())
    opener = shutil.which("steam")
    if not opener:
        return "no steam"
    try:
        icon = home / ".local/share/icons/deckpass.png"
        packed = Path(__file__).resolve().parent.parent / "deckpass.png"    # in the AppImage
        if packed.is_file():
            icon.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(packed, icon)
        entry = home / ".local/share/applications/deckpass.desktop"
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_text(desktop_entry(image(), icon), encoding="utf-8")
        entry.chmod(0o755)
        marker.touch()
        # Steam needs the system's libraries, not the ones we carry
        env = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
        subprocess.Popen([opener, "steam://addnonsteamgame/" + urllib.parse.quote(str(entry), safe="")],
                         env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as e:
        print(f"add to Steam: {e}")
        return "failed"
    return "sent"
