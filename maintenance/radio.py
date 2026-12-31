"""What the tool looks up for itself: Bluetooth, and how the passing helper says it is doing.

The game does none of this. The tool only reads: it asks BlueZ for its list, and never starts a scan, advertises or
connects. "Looking" and signal strengths are there because the game's passing helper is looking.
"""
import asyncio
import threading
import time

import family
from store import read_json

SERVICE = "dec40000-9c1b-4e0a-b7d3-0a55c0ffee01"      # what a Deckpass advertises (the same as passcore.SERVICE)
EVERY = 5                       # seconds between looks


class Report:
    """Turns what can be seen into lines, only when something that matters has changed."""

    def __init__(self, folder):
        self.folder, self.started = folder, time.monotonic()
        self.heard, self.ours_heard = set(), set()      # counted here, never written down
        self.adapter_said = self.state_said = None

    def helper(self):
        """How passing says it is doing: the status the game already keeps for its tray icon."""
        status = read_json(self.folder / "status.json", {})
        try:
            fresh = time.time() - float(status.get("at", 0)) < 60
        except (TypeError, ValueError, OverflowError):
            fresh = False                               # not a time: as good as old
        me = read_json(family.active_folder(self.folder) / "profile.json", {})
        said = (str(status.get("state"))[:40] if fresh else "not running", bool(status.get("bluetooth")),
                (self.folder / "paused").exists(), me.get("passing"), bool(me.get("done")),
                str(status.get("version") or "unknown")[:40] if fresh else None)
        if said == self.state_said:
            return []
        self.state_said = said
        state, radio, paused, setting, done, build = said
        return [f"passing is {state}, Bluetooth {'on' if radio else 'off'}, setting {setting}"
                f"{' (paused from the tray)' if paused else ''}, set up {done}"
                + (f", DECKPASS {build}" if build else "")]

    def radio(self, objects):
        """objects: BlueZ's list, as {path: {interface: {name: value}}}."""
        adapter = next((f for f in objects.values() if "org.bluez.Adapter1" in f), {})
        value = lambda face, name: getattr(adapter.get(face, {}).get(name), "value", "?")
        near = {path: f["org.bluez.Device1"] for path, f in objects.items()
                if "org.bluez.Device1" in f and "RSSI" in f["org.bluez.Device1"]}
        ours = {path: d for path, d in near.items() if "UUIDs" in d and SERVICE in d["UUIDs"].value}
        self.heard |= set(near)
        self.ours_heard |= set(ours)
        # how many strangers' gadgets are about comes and goes all day: that alone is no news
        news = (bool(ours), len(self.ours_heard),
                value("org.bluez.LEAdvertisingManager1", "ActiveInstances"),
                value("org.bluez.Adapter1", "Discovering"), value("org.bluez.Adapter1", "Powered"),
                value("org.bluez.Adapter1", "Discoverable"))
        if news == self.adapter_said:
            return []
        self.adapter_said = news
        signals = [d["RSSI"].value for d in ours.values()]
        out = [f"since recording began {round((time.monotonic() - self.started) / 60)} min ago: "
               f"{len(self.heard)} devices heard, {len(self.ours_heard)} running Deckpass"
               + (f"; strongest Deckpass signal now {max(signals)}" if signals else ""),
               f"scan: {len(near)} Bluetooth devices in range, {len(ours)} running Deckpass; "
               f"advertising {news[2]}, looking {news[3]}, powered {news[4]}, discoverable {news[5]}"]
        if not ours:
            out.append("PASS = FALSE: no other Deckpass seen")
        return out


async def bluez():
    """A way to ask BlueZ for its list."""
    from dbus_fast import BusType, Message
    from dbus_fast.aio import MessageBus
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()

    async def objects():
        reply = await bus.call(Message(destination="org.bluez", path="/",
                                       interface="org.freedesktop.DBus.ObjectManager", member="GetManagedObjects"))
        if reply.error_name:
            raise RuntimeError(reply.error_name)
        return reply.body[0]
    return objects, bus


class Watcher(threading.Thread):
    """Looks every few seconds while recording, off the window's thread."""

    def __init__(self, folder):
        super().__init__(daemon=True)
        self.report, self.done = Report(folder), threading.Event()
        self.lines = []             # picked up by the recorder
        self.lock = threading.Lock()

    def add(self, lines):
        with self.lock:
            self.lines += lines

    def take(self):
        with self.lock:
            out, self.lines = self.lines, []
        return out

    async def watch(self):
        try:
            objects, bus = await bluez()
        except Exception as e:
            objects, bus = None, None
            self.add([f"Bluetooth cannot be looked at here: {type(e).__name__}: {e}"])
        failed = None
        while not self.done.is_set():
            try:
                self.add(self.report.helper())
                if objects:
                    self.add(self.report.radio(await asyncio.wait_for(objects(), 10)))
            except Exception as e:
                said = f"could not look: {type(e).__name__}: {e}"
                if said != failed:
                    failed = said
                    self.add([said])
            await asyncio.get_running_loop().run_in_executor(None, self.done.wait, EVERY)
        if bus:
            bus.disconnect()

    def run(self):
        asyncio.run(self.watch())
