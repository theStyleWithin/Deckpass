"""The background helper that does the passing, over Bluetooth LE through BlueZ.

It advertises a Deckpass service and looks for the same one. On finding a peer
it says who it is, reads the peer's signed card in pieces and leaves it in the
inbox for the cafe to pick up. No internet, no root.
"""
import asyncio
import re
import subprocess
import time

from dbus_fast import BusType, DBusError, Message, MessageType, PropertyAccess, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, dbus_property, method

import card
import debuglog
import family
import passcore
from passcore import AGAIN_AFTER, BASE, HEADER, HELLO, SERVICE, TICK, chunk_uuid, remind  # noqa: F401
from store import data_dir, single_instance
from tray import Tray

APP = "/org/deckpass/app"
ADVERT = APP + "/advert"


TROUBLE = re.compile(r"(?i)segfault|core.?dump|sig(segv|abrt)|abort|assert|fail|error|advertis|"
                     r"bluetooth daemon|stopp|start(ed|ing) bluetooth|terminat")

class Service(ServiceInterface):
    def __init__(self):
        super().__init__("org.bluez.GattService1")

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return SERVICE

    @dbus_property(access=PropertyAccess.READ)
    def Primary(self) -> "b":
        return True


class Characteristic(ServiceInterface):
    def __init__(self, uuid, flags, read=None, write=None):
        super().__init__("org.bluez.GattCharacteristic1")
        self.uuid, self.flags, self.read, self.write = uuid, flags, read, write

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return self.uuid

    @dbus_property(access=PropertyAccess.READ)
    def Service(self) -> "o":
        return APP + "/service0"

    @dbus_property(access=PropertyAccess.READ)
    def Flags(self) -> "as":
        return self.flags

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        device = options["device"].value if "device" in options else ""
        offset = options["offset"].value if "offset" in options else 0
        value = self.read(device) if self.read else None
        if value is None:
            raise DBusError("org.bluez.Error.NotPermitted", "not allowed")
        return value[offset:]

    @method()
    def WriteValue(self, value: "ay", options: "a{sv}"):
        device = options["device"].value if "device" in options else ""
        if self.write:
            self.write(device, bytes(value))


class Advert(ServiceInterface):
    released = False            # BlueZ let go of it: register again

    def __init__(self):
        super().__init__("org.bluez.LEAdvertisement1")

    @dbus_property(access=PropertyAccess.READ)
    def Discoverable(self) -> "b":
        # Low Energy only. A discoverable PC is otherwise taken for a classic device too, and the
        # other side then tries to connect that way and never finds the card.
        return False

    @dbus_property(access=PropertyAccess.READ)
    def Type(self) -> "s":
        return "peripheral"

    @dbus_property(access=PropertyAccess.READ)
    def ServiceUUIDs(self) -> "as":
        return [SERVICE]

    @method()
    def Release(self):
        self.released = True


class Helper(passcore.Passer):
    advert = drift = None

    def __init__(self, bus, folder, home=None, root=None):
        super().__init__(folder, home, root)
        self.bus = bus

    def export(self):
        self.bus.export(APP + "/service0", Service())
        chars = [Characteristic(HELLO, ["write"], write=self.hello),
                 Characteristic(HEADER, ["read"], read=self.serve(self.header))]
        for i in range(card.PIECES):
            chars.append(Characteristic(chunk_uuid(i), ["read"], read=self.serve(
                lambda i=i: self.card[i * card.PIECE:(i + 1) * card.PIECE])))
        for n, char in enumerate(chars):
            self.bus.export(f"{APP}/service0/char{n}", char)
        self.advert = Advert()
        self.bus.export(ADVERT, self.advert)

    # ---- BlueZ --------------------------------------------------------------
    async def call(self, path, interface, member, signature="", body=(), timeout=20):
        reply = await asyncio.wait_for(self.bus.call(Message(
            destination="org.bluez", path=path, interface=interface, member=member,
            signature=signature, body=list(body))), timeout)
        if reply.message_type == MessageType.ERROR:
            why = f" ({reply.body[0]})" if reply.body and isinstance(reply.body[0], str) else ""
            raise RuntimeError(f"{member}: {reply.error_name}{why}")
        return reply.body

    async def quietly(self, *args):
        try:
            await self.call(*args)
        except Exception:
            pass

    async def objects(self):
        return (await self.call("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects"))[0]

    async def start(self):
        path = self.adapter
        self.build_card()
        if self.advert:
            self.advert.released = False
        try:
            await self.call(path, "org.bluez.GattManager1", "RegisterApplication", "oa{sv}", [APP, {}])
            await self.call(path, "org.bluez.LEAdvertisingManager1", "RegisterAdvertisement",
                            "oa{sv}", [ADVERT, {}])
            await self.call(path, "org.bluez.Adapter1", "SetDiscoveryFilter", "a{sv}", [{
                "Transport": Variant("s", "le"), "UUIDs": Variant("as", [SERVICE])}])
        except BaseException:           # half registered would refuse every later try as AlreadyExists
            await self.unregister()
            raise
        self.active = True
        self.scanned = max(self.scanned, time.monotonic() - 45)     # first report after 15 s of looking

    async def find_adapter(self):
        """(path, switched on) of the Bluetooth adapter, or (None, False)."""
        for path, faces in (await self.objects()).items():
            if "org.bluez.GattManager1" in faces and "org.bluez.LEAdvertisingManager1" in faces:
                power = faces.get("org.bluez.Adapter1", {}).get("Powered")
                return path, power is None or bool(power.value)
        return None, False

    async def check_radio(self):
        """Kept up to date even while passing is paused, so the light stays true."""
        try:
            self.radio = (await self.find_adapter())[1]
        except Exception:
            self.radio = False

    async def switch_on(self, path):
        await self.call(path, "org.freedesktop.DBus.Properties", "Set", "ssv",
                        ["org.bluez.Adapter1", "Powered", Variant("b", True)])

    def unblock(self):
        """Desktop Bluetooth switches often block the radio as well as powering it off."""
        try:
            subprocess.run(["rfkill", "unblock", "bluetooth"], capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass

    async def bluetooth_ready(self):
        """Is Bluetooth on? Switch it on only if you asked for that in the tray."""
        path, on = await self.find_adapter()
        if on or not (self.root / "bluetooth-on").exists():
            self.denied = False
        if not on and (self.root / "bluetooth-on").exists():
            self.unblock()
            await asyncio.sleep(min(TICK, 1))
            path, on = await self.find_adapter()
            if path and not on:
                try:
                    await self.switch_on(path)
                    on = True
                except RuntimeError as e:       # this PC wants permission
                    print(f"could not switch Bluetooth on: {e}", flush=True)
            self.denied = not on
        self.radio = on
        if not path:
            raise RuntimeError("NO BLUETOOTH FOUND")
        self.adapter = path
        return on

    def ask_password(self):
        """The system's own password box, for PCs that only let an administrator do this."""
        try:
            subprocess.run(["pkexec", "/bin/sh", "-c", "rfkill unblock bluetooth; timeout 15 bluetoothctl power on"],
                           capture_output=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as e:
            print(f"could not ask for permission: {e}", flush=True)

    async def turn_on(self):
        """You just ticked the box in the tray: switch on now, asking if this PC needs it."""
        try:
            if not await self.bluetooth_ready():
                await asyncio.to_thread(self.ask_password)
                await asyncio.sleep(min(TICK, 2))
                await self.bluetooth_ready()
        except Exception as e:
            print(f"could not switch Bluetooth on: {type(e).__name__}: {e}", flush=True)

    async def stop(self):
        if not self.active:
            return
        self.active = False
        self.allowed.clear()
        await self.unregister()

    async def unregister(self):
        await self.quietly(self.adapter, "org.bluez.Adapter1", "StopDiscovery")
        await self.quietly(self.adapter, "org.bluez.LEAdvertisingManager1",
                           "UnregisterAdvertisement", "o", [ADVERT])
        await self.quietly(self.adapter, "org.bluez.GattManager1", "UnregisterApplication", "o", [APP])

    async def lapsed(self):
        """Has BlueZ forgotten us: restarted, reset the adapter, or the machine slept?"""
        slept, self.drift = self.drift, time.time() - time.monotonic()      # only one clock runs in sleep
        if self.advert and self.advert.released:
            return "it let go of our signal"
        if slept is not None and self.drift - slept > 30:
            return "this machine slept"
        manager = (await self.objects()).get(self.adapter, {}).get("org.bluez.LEAdvertisingManager1", {})
        gone = "ActiveInstances" in manager and manager["ActiveInstances"].value == 0
        self.silent = self.silent + 1 if gone else 0
        if self.silent >= 2:                        # twice running: a moment's gap is not a loss
            self.silent = 0
            return "no signal is going out"
        return ""

    async def why_dropped(self):
        def read():
            try:
                ran = subprocess.run(["journalctl", "-u", "bluetooth", "-o", "cat", "--no-pager", "--since", "-90s"],
                                     capture_output=True, text=True, timeout=8)
            except (OSError, subprocess.SubprocessError) as e:
                return f"could not be read: {type(e).__name__}"
            # only what tells of a failure: other devices' names stay out of the report
            told = [line[:200] for line in ran.stdout.splitlines() if TROUBLE.search(line)]
            return "\n".join(told[-12:]) or "nothing about a failure that this user may read"
        return await asyncio.to_thread(read)

    async def characteristics(self, device):
        for _ in range(40):
            found = {}
            for path, faces in (await self.objects()).items():
                char = faces.get("org.bluez.GattCharacteristic1")
                if char and path.startswith(device + "/"):
                    found[char["UUID"].value] = path
            if HELLO in found and HEADER in found and chunk_uuid(card.PIECES - 1) in found:
                return found
            await asyncio.sleep(0.25)
        raise RuntimeError("service did not appear")

    async def read(self, path):
        body = await self.call(path, "org.bluez.GattCharacteristic1", "ReadValue", "a{sv}", [{}])
        return bytes(body[0])

    async def meet(self, device):
        try:
            await self.quietly(self.adapter, "org.bluez.Adapter1", "StopDiscovery")    # many radios cannot do both
            await self.call(device, "org.bluez.Device1", "Connect")
            chars = await self.characteristics(device)

            async def write(uuid, value):
                await self.call(chars[uuid], "org.bluez.GattCharacteristic1", "WriteValue", "aya{sv}", [value, {}])

            return await self.exchange(device, write, lambda uuid: self.read(chars[uuid]))
        except Exception as e:      # a peer must never be able to stop the helper
            self.note(f"PASS = FALSE at step '{self.stage}': {type(e).__name__}: {e}")
            return False
        finally:
            try:
                known = (await self.objects()).get(device, {}).get("org.bluez.Device1", {})
                if not ("Paired" in known and known["Paired"].value):
                    await self.quietly(device, "org.bluez.Device1", "Disconnect")
                    await self.quietly(self.adapter, "org.bluez.Adapter1", "RemoveDevice", "o", [device])
            except Exception:
                pass

    # ---- looking around ------------------------------------------------------
    silent = 0                  # checks running with no signal going out
    scanned = -1e9
    started = None
    heard, ours_heard = (), ()  # everything picked up since starting, and which were Deckpass

    def summary(self, objects):
        """Once a minute, for DEBUG MODE: what the radio can see."""
        adapter = objects.get(self.adapter, {})
        value = lambda face, name: getattr(adapter.get(face, {}).get(name), "value", "?")
        near = [f["org.bluez.Device1"] for f in objects.values()
                if "org.bluez.Device1" in f and "RSSI" in f["org.bluez.Device1"]]
        ours = sum(1 for d in near if "UUIDs" in d and SERVICE in d["UUIDs"].value)
        signals = [d["RSSI"].value for d in near if "UUIDs" in d and SERVICE in d["UUIDs"].value]
        self.note(f"since starting {round((time.monotonic() - self.started) / 60)} min ago: "
                  f"{len(self.heard)} devices heard, {len(self.ours_heard)} running Deckpass; "
                  f"signal lost {self.drops} times lately"
                  + (f"; strongest Deckpass signal now {max(signals)}" if signals else ""), False)
        self.note(f"scan: {len(near)} Bluetooth devices in range, {ours} running Deckpass; "
                  f"advertising {value('org.bluez.LEAdvertisingManager1', 'ActiveInstances')}, "
                  f"looking {value('org.bluez.Adapter1', 'Discovering')}, "
                  f"powered {value('org.bluez.Adapter1', 'Powered')}, "
                  f"discoverable {value('org.bluez.Adapter1', 'Discoverable')}", False)
        if not ours:
            self.note("PASS = FALSE: no other Deckpass seen", False)
    async def look(self):
        try:
            await self.call(self.adapter, "org.bluez.Adapter1", "StartDiscovery")
        except RuntimeError as e:
            if "InProgress" not in str(e):
                raise
        objects = await self.objects()
        if self.started is None:
            self.started, self.heard, self.ours_heard = time.monotonic(), set(), set()
        for path, faces in objects.items():        # counted here, never written down
            device = faces.get("org.bluez.Device1")
            if device and "RSSI" in device:
                self.heard.add(path)
                if "UUIDs" in device and SERVICE in device["UUIDs"].value:
                    self.ours_heard.add(path)
        if debuglog.on() and time.monotonic() - self.scanned >= 60:
            self.scanned = time.monotonic()
            self.summary(objects)
        for path, faces in objects.items():
            device = faces.get("org.bluez.Device1")
            if not device or "RSSI" not in device or "UUIDs" not in device:
                continue
            if SERVICE not in device["UUIDs"].value:
                continue
            if self.due_again(path):
                self.note(f"found another Deckpass nearby (signal {device['RSSI'].value}), connecting")
                await self.met(path, lambda path=path: self.meet(path))


async def make():
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    return Helper(bus, family.active_folder(data_dir()), root=data_dir())


def main():
    lock = single_instance(data_dir(), "helper.lock")
    try:
        asyncio.run(passcore.serve(make, Tray))
    finally:
        lock.close()


if __name__ == "__main__":
    main()
