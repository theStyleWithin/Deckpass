"""The system tray icon for the background helper (the StatusNotifierItem standard).

Desktop Mode on the Deck and most Linux desktops show it. Steam's Game Mode has
no tray, so there the helper just runs unseen.
"""
import asyncio
import os

from dbus_fast import BusType, Message, MessageType, PropertyAccess, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, dbus_property, method, signal

import traylink
from traycore import BLUETOOTH, SOUND, Core, icon, open_command  # noqa: F401  (open_command: used by tests)

WATCHER = "org.kde.StatusNotifierWatcher"
ITEM_PATH, MENU_PATH = "/StatusNotifierItem", "/MenuBar"
ITEM_PATH, MENU_PATH = "/StatusNotifierItem", "/MenuBar"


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
        return self.tray.entries()

    def props(self, number):
        if number == 0:
            return {"children-display": Variant("s", "submenu")}
        label, enabled = self.tray.entries()[number]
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
            children = [Variant("(ia{sv}av)", [n, self.props(n), []]) for n in self.tray.entries()]
        known = parent == 0 or parent in self.entries()
        return [self.revision, [parent, self.props(parent) if known else {}, children]]

    @method()
    def GetGroupProperties(self, ids: "ai", names: "as") -> "a(ia{sv})":
        wanted = ids or [0, *self.tray.entries()]
        return [[n, self.props(n)] for n in wanted if n == 0 or n in self.tray.entries()]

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


class Tray(Core):
    def __init__(self, helper, on_quit):
        super().__init__(helper, on_quit)
        self.item, self.menu = Item(self), Menu(self)
        self.bus, self.note_id, self.sending = None, 0, None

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

    def notify(self, count):
        """A system notification that counts up, replacing itself instead of piling up."""
        self.should_chime()
        if self.bus:
            self.sending = asyncio.ensure_future(self._notify(count))

    async def _notify(self, count):
        text = self.arrived(count)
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
        try:
            await bus.request_name(name)
        except Exception:           # a sandbox may not allow that name; our own bus address does too
            name = bus.unique_name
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
