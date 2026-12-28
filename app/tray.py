"""The system tray icon for the background helper (the StatusNotifierItem standard).

Desktop Mode on the Deck and most Linux desktops show it. Steam's Game Mode has
no tray, so there the helper just runs unseen.
"""
import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

from dbus_fast import BusType, Message, MessageType, PropertyAccess, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, dbus_property, method, signal

from store import read_json
import awards
import traylink

WATCHER = "org.kde.StatusNotifierWatcher"
ITEM_PATH, MENU_PATH = "/StatusNotifierItem", "/MenuBar"
STATUS, VISITORS, OPEN, PAUSE, QUIT, BLUETOOTH, LIGHT, SOUND = 1, 2, 3, 4, 5, 6, 7, 8
WINDOW, HIDE, MUSIC, CLOSE = 9, 10, 11, 12

CUP = ["......................",
       "......s....s..........",
       ".....s....s...........",
       "......s....s..........",
       "......................",
       "...oooooooooooo.......",
       "...ogggggggggoooooo...",
       "...ogggggggggo....o...",
       "...ogggggggggo....o...",
       "...ogggggggggo....o...",
       "...ogggggggggoooooo...",
       "....ogggggggoo........",
       ".....ooooooo..........",
       "......................",
       ".oooooooooooooooo.....",
       "..oooooooooooooo......"]


LIGHTS = {True: (80, 210, 110), False: (232, 76, 76)}       # Bluetooth on, off


def icon(passing=True, bluetooth=True):
    """[[width, height, ARGB bytes]], drawn here so the helper needs no graphics library.

    The cup is gold while passing and grey when not; the dot says whether Bluetooth is on.
    """
    gold = (240, 184, 80) if passing else (150, 140, 135)
    colors = {"o": (244, 226, 190), "g": gold, "s": (170, 170, 190)}
    rows = ["." * 22] * 3 + CUP + ["." * 22] * 3
    data = bytearray()
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            from_light = (x - 17) ** 2 + (y - 17) ** 2
            if from_light <= 14:
                data += bytes((255, *LIGHTS[bluetooth]))
            elif from_light <= 25:
                data += bytes((255, 25, 18, 25))            # dark ring, so it shows on any panel
            elif c == "." or (not passing and c == "s"):
                data += bytes(4)
            else:
                data += bytes((255, *colors[c]))
    return [[22, len(rows), bytes(data)]]


class Item(ServiceInterface):
    def __init__(self, tray):
        super().__init__("org.kde.StatusNotifierItem")
        self.tray = tray

    @dbus_property(access=PropertyAccess.READ)
    def Category(self) -> "s":
        return "ApplicationStatus"

    @dbus_property(access=PropertyAccess.READ)
    def Id(self) -> "s":
        return "deckpass"

    @dbus_property(access=PropertyAccess.READ)
    def Title(self) -> "s":
        return "Deckpass"

    @dbus_property(access=PropertyAccess.READ)
    def Status(self) -> "s":
        return "Active"

    @dbus_property(access=PropertyAccess.READ)
    def IconName(self) -> "s":
        return ""

    @dbus_property(access=PropertyAccess.READ)
    def IconPixmap(self) -> "a(iiay)":
        return icon(self.tray.shown[0] == "Passing: on", self.tray.shown[4])

    @dbus_property(access=PropertyAccess.READ)
    def ToolTip(self) -> "(sa(iiay)ss)":
        light = "Bluetooth: " + ("on" if self.tray.shown[4] else "off")
        return ["", [], "Deckpass", " · ".join((light, *self.tray.shown[:2]))]

    @dbus_property(access=PropertyAccess.READ)
    def ItemIsMenu(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def Menu(self) -> "o":
        return MENU_PATH

    @method()
    def Activate(self, x: "i", y: "i"):
        self.tray.open_cafe()

    @method()
    def SecondaryActivate(self, x: "i", y: "i"):
        self.tray.open_cafe()

    @method()
    def ContextMenu(self, x: "i", y: "i"):
        pass

    @method()
    def Scroll(self, delta: "i", orientation: "s"):
        pass

    @signal()
    def NewIcon(self):
        pass

    @signal()
    def NewToolTip(self):
        pass


class Menu(ServiceInterface):
    def __init__(self, tray):
        super().__init__("com.canonical.dbusmenu")
        self.tray, self.revision = tray, 1

    def entries(self):
        status, visitors, paused, _, radio, _, window = self.tray.shown
        hidden, quiet = window or (False, False)
        light = "🟢 Bluetooth is on" if radio else "🔴 Bluetooth is off"
        return {LIGHT: (light, False), STATUS: (status, False), VISITORS: (visitors, False), OPEN: ("Open Deckpass", True),
                WINDOW: ("Open in a window", True),
                HIDE: ("Minimize to tray", window is not None and not hidden),
                MUSIC: ("Play cafe sounds" if quiet else "Pause cafe sounds", window is not None),
                CLOSE: ("Close the cafe", window is not None),
                PAUSE: ("Resume passing" if paused else "Pause passing", True),
                BLUETOOTH: ("Turn Bluetooth on for me", True),
                SOUND: ("Notification sound", True),
                QUIT: ("Quit until next start", True)}

    def props(self, number):
        if number == 0:
            return {"children-display": Variant("s", "submenu")}
        label, enabled = self.entries()[number]
        props = {"label": Variant("s", label), "enabled": Variant("b", enabled)}
        if number == BLUETOOTH:
            props["toggle-type"] = Variant("s", "checkmark")
            props["toggle-state"] = Variant("i", int(self.tray.shown[3]))
        if number == SOUND:
            props["toggle-type"] = Variant("s", "checkmark")
            props["toggle-state"] = Variant("i", int(self.tray.shown[5]))
        return props

    @dbus_property(access=PropertyAccess.READ)
    def Version(self) -> "u":
        return 3

    @dbus_property(access=PropertyAccess.READ)
    def Status(self) -> "s":
        return "normal"

    @dbus_property(access=PropertyAccess.READ)
    def TextDirection(self) -> "s":
        return "ltr"

    @method()
    def GetLayout(self, parent: "i", depth: "i", names: "as") -> "u(ia{sv}av)":
        children = []
        if parent == 0 and depth != 0:
            children = [Variant("(ia{sv}av)", [n, self.props(n), []]) for n in self.entries()]
        known = parent == 0 or parent in self.entries()
        return [self.revision, [parent, self.props(parent) if known else {}, children]]

    @method()
    def GetGroupProperties(self, ids: "ai", names: "as") -> "a(ia{sv})":
        wanted = ids or [0, *self.entries()]
        return [[n, self.props(n)] for n in wanted if n == 0 or n in self.entries()]

    @method()
    def GetProperty(self, number: "i", name: "s") -> "v":
        known = number == 0 or number in self.entries()
        return (self.props(number) if known else {}).get(name, Variant("s", ""))

    @method()
    def Event(self, number: "i", event: "s", data: "v", stamp: "u"):
        if event == "clicked":
            self.tray.clicked(number)

    @method()
    def EventGroup(self, events: "a(isvu)") -> "ai":
        for number, event, _, _ in events:
            if event == "clicked":
                self.tray.clicked(number)
        return []

    @method()
    def AboutToShow(self, number: "i") -> "b":
        return self.tray.refresh()

    @method()
    def AboutToShowGroup(self, ids: "ai") -> "aiai":
        return [[0] if self.tray.refresh() else [], []]

    @signal()
    def LayoutUpdated(self) -> "ui":
        return [self.revision, 0]


def open_command():
    image = os.environ.get("APPIMAGE")
    if image:
        return [image]
    return [sys.executable, str(Path(__file__).resolve().parent / "deckpass.py")]


class Tray:
    def __init__(self, helper, on_quit):
        self.helper, self.on_quit = helper, on_quit
        self.folder = Path(helper.root)        # pause, status and the switch are device-wide
        self.shown = self.read()
        self.item, self.menu = Item(self), Menu(self)
        self.bus, self.note_id, self.sending = None, 0, None

    def read(self):
        """(status line, visitors line, paused by you, may switch Bluetooth on, Bluetooth is on,
        notification sound is on)"""
        paused = (self.folder / "paused").exists()
        saved = read_json(self.folder / "status.json", {})
        state = saved.get("state")
        status = "Passing: paused" if paused else {
            "ON": "Passing: on", "OFF": "Passing: off for now",
            "NO BLUETOOTH": "Passing: no Bluetooth", "BLUETOOTH OFF": "Passing: Bluetooth is off",
            "BLUETOOTH BLOCKED": "Passing: Bluetooth needs permission"}.get(state, "Passing: starting")
        try:
            waiting = len(list((Path(self.helper.folder) / "inbox").glob("*.card")))
        except OSError:
            waiting = 0
        visitors = {0: "No new visitors", 1: "1 visitor waiting"}.get(waiting, f"{waiting} visitors waiting")
        cafe = traylink.cafe(self.folder)
        window = None if cafe is None else (cafe.get("hidden") is True, cafe.get("quiet") is True)
        return status, visitors, paused, (self.folder / "bluetooth-on").exists(), saved.get("bluetooth") is True, \
            awards.sound_on(self.folder), window

    def refresh(self):
        now = self.read()
        if now == self.shown:
            return False
        self.shown = now
        self.menu.revision += 1
        self.menu.LayoutUpdated()
        self.item.NewIcon()
        self.item.NewToolTip()
        return True

    def clicked(self, number):
        if number == OPEN:
            self.open_cafe()
        elif number == WINDOW:
            self.open_cafe(window=True)
        elif number in (HIDE, MUSIC, CLOSE):
            traylink.ask(self.folder, {HIDE: "tray", MUSIC: "sound", CLOSE: "close"}[number])
        elif number == PAUSE:
            flag = self.folder / "paused"
            flag.unlink() if flag.exists() else flag.touch()
            self.refresh()
        elif number == BLUETOOTH:
            flag = self.folder / "bluetooth-on"
            if flag.exists():
                flag.unlink()
            else:
                flag.touch()
                self.asking = asyncio.ensure_future(self.helper.turn_on())
            self.refresh()
        elif number == SOUND:
            awards.switch_sound(self.folder)
            self.refresh()
        elif number == QUIT:
            window = traylink.cafe(self.folder)
            if window and window.get("hidden"):
                traylink.ask(self.folder, "show")       # without the icon there would be no way back
            self.on_quit()

    def open_cafe(self, window=False):
        if traylink.cafe(self.folder):              # already open: just bring it back
            traylink.ask(self.folder, "window" if window else "show")
            return
        command = open_command() + (["--windowed"] if window else [])
        try:
            # its own unit, so restarting the helper never closes your cafe
            if shutil.which("systemd-run") and subprocess.run(
                    ["systemd-run", "--user", "--collect", "--quiet", "--", *command],
                    capture_output=True, timeout=10).returncode == 0:
                return
            subprocess.Popen(command, start_new_session=True)
        except (OSError, subprocess.SubprocessError) as e:
            print("could not open the cafe:", e, flush=True)

    def notify(self, count):
        """A system notification that counts up, replacing itself instead of piling up."""
        # the owner of the cafe that is passing chose whether to hear about it
        self.chime = read_json(self.helper.folder / "cafe.json", {}).get("notify") is True
        if self.chime and awards.sound_on(self.folder):
            awards.ring(self.helper.folder)
        if self.bus:
            self.sending = asyncio.ensure_future(self._notify(count))

    async def _notify(self, count):
        text = f"Deckpass received {count} visitor{'' if count == 1 else 's'}!"
        try:
            reply = await asyncio.wait_for(self.bus.call(Message(
                destination="org.freedesktop.Notifications", path="/org/freedesktop/Notifications",
                interface="org.freedesktop.Notifications", member="Notify", signature="susssasa{sv}i",
                body=["Deckpass", self.note_id, "", text, "", [],
                      {"desktop-entry": Variant("s", "deckpass"),
                       "suppress-sound": Variant("b", self.chime)}, -1])), 10)
            if reply.message_type != MessageType.ERROR:
                self.note_id = reply.body[0]
        except Exception as e:      # no notification service: nothing to show it on
            print(f"notification: {type(e).__name__}: {e}", flush=True)

    async def owner(self, bus):
        reply = await bus.call(Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus",
                                       interface="org.freedesktop.DBus", member="GetNameOwner",
                                       signature="s", body=[WATCHER]))
        return None if reply.message_type == MessageType.ERROR else reply.body[0]

    async def run(self, interval=2):
        """Show the icon whenever a tray exists, including one that appears later."""
        try:
            bus = await MessageBus(bus_type=BusType.SESSION).connect()
        except Exception as e:      # no desktop session: pass without an icon
            print(f"no tray: {e}", flush=True)
            return
        self.bus = bus
        bus.export(ITEM_PATH, self.item)
        bus.export(MENU_PATH, self.menu)
        name = f"org.kde.StatusNotifierItem-{os.getpid()}-1"
        await bus.request_name(name)
        known = None
        while bus.connected:
            try:
                owner = await self.owner(bus)
                if owner and owner != known:
                    await bus.call(Message(destination=WATCHER, path="/StatusNotifierWatcher",
                                           interface=WATCHER, member="RegisterStatusNotifierItem",
                                           signature="s", body=[name]))
                known = owner
                if owner:
                    traylink.tray_says(self.folder)     # the cafe only hides while this is true
                self.refresh()
            except Exception as e:  # the icon must never stop the passing
                print(f"tray: {type(e).__name__}: {e}", flush=True)
            await asyncio.sleep(interval)
