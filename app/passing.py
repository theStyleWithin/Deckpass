"""The background helper that does the passing, over Bluetooth LE through BlueZ.

It advertises a Deckpass service and looks for the same one. On finding a peer
it says who it is, reads the peer's signed card in pieces and leaves it in the
inbox for the cafe to pick up. No internet, no root.
"""
import asyncio
import datetime
import hashlib
import json
import os
import random
import subprocess
import time
from pathlib import Path

from dbus_fast import BusType, DBusError, Message, MessageType, PropertyAccess, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, dbus_property, method

import card
import state
import awards
import clock
import plans
import family
import games
import hardware
import recipes
from me import Me
from store import data_dir, read_json, single_instance, write_json
from tray import Tray

BASE = "dec4{:04x}-9c1b-4e0a-b7d3-0a55c0ffee01"
SERVICE, HELLO, HEADER = BASE.format(0), BASE.format(1), BASE.format(2)
APP = "/org/deckpass/app"
ADVERT = APP + "/advert"
AGAIN_AFTER = float(os.environ.get("DECKPASS_AGAIN_AFTER", "600"))
TICK = float(os.environ.get("DECKPASS_TICK", "3"))


def chunk_uuid(i):
    return BASE.format(0x100 + i)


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
    def __init__(self):
        super().__init__("org.bluez.LEAdvertisement1")

    @dbus_property(access=PropertyAccess.READ)
    def Type(self) -> "s":
        return "peripheral"

    @dbus_property(access=PropertyAccess.READ)
    def ServiceUUIDs(self) -> "as":
        return [SERVICE]

    @method()
    def Release(self):
        pass


class Helper:
    def __init__(self, bus, folder, home=None, root=None):
        self.bus, self.home = bus, home
        # root holds what belongs to the whole device; folder is one profile's
        self.root, self.family = Path(root or folder), root is not None
        self.adopt(folder)
        self.allowed = {}       # device path -> peer id that said hello
        self.tried = {}         # device path -> monotonic time
        self.adapter, self.active, self.denied = None, False, False
        self.radio = False       # is Bluetooth on, for the tray light
        self.on_visitor = None   # told how many have arrived today

    # ---- settings and our own card ------------------------------------------
    def adopt(self, folder):
        """Pass as this profile: its card, its visitors."""
        self.folder = Path(folder)
        self.key = card.load_key(self.folder / "key")
        self.id = card.id_for(card.public_bytes(self.key))
        self.card, self.built = b"", 0.0
        self.reload()

    def reload(self):
        self.me = Me(self.folder)
        if self.family:
            family.inherit(self.root, self.me)

    def wanted(self):
        d = self.me.data
        if (self.root / "paused").exists():        # paused from the tray
            return False
        return d["done"] and self.me.passing_allowed(time.localtime().tm_hour)

    def blocked(self):
        return self.me.blocked_ids()

    def build_card(self):
        # HARD RULE: nothing from the calendar (plans.json, or "played" in cafe.json) ever goes in the card
        d = self.me.data
        try:
            picture = (self.folder / "card.jpg").read_bytes()
        except OSError:
            picture = b""
        last, favorites, most = games.card_games(d["shared"], d["favorites"], self.home)
        shown = (hardware.device() if self.me.says("device") else "", hardware.system() if self.me.says("os") else "")
        cafe = None
        if d["share_cafe"] and d["role"] != "child" and not d["child"]:
            saved = read_json(self.folder / "cafe.json", {})
            if isinstance(saved, dict) and isinstance(saved.get("pieces"), list):
                try:
                    cafe = state.pack(state.cleaned(saved))
                except (KeyError, TypeError, ValueError, AttributeError):
                    pass
        self.card = card.build(self.key, d["name"], d["status"], picture, last, favorites, most, *shown, bring=recipes.mine(self.id),
                               look=d.get("avatar"), cafe=cafe)
        self.built = time.monotonic()

    def header(self):
        return json.dumps({"v": card.VERSION, "id": self.id, "size": len(self.card),
                           "sha256": hashlib.sha256(self.card).hexdigest()}).encode()

    def hello(self, device, value):
        peer = value.decode("ascii", "replace")[:16]
        if self.active and peer.isalnum() and peer not in self.blocked():
            self.allowed[device] = peer
        else:
            self.allowed.pop(device, None)

    def serve(self, data):
        return lambda device: data() if self.active and device in self.allowed else None

    def export(self):
        self.bus.export(APP + "/service0", Service())
        chars = [Characteristic(HELLO, ["write"], write=self.hello),
                 Characteristic(HEADER, ["read"], read=self.serve(self.header))]
        for i in range(card.PIECES):
            chars.append(Characteristic(chunk_uuid(i), ["read"], read=self.serve(
                lambda i=i: self.card[i * card.PIECE:(i + 1) * card.PIECE])))
        for n, char in enumerate(chars):
            self.bus.export(f"{APP}/service0/char{n}", char)
        self.bus.export(ADVERT, Advert())

    # ---- BlueZ --------------------------------------------------------------
    async def call(self, path, interface, member, signature="", body=(), timeout=20):
        reply = await asyncio.wait_for(self.bus.call(Message(
            destination="org.bluez", path=path, interface=interface, member=member,
            signature=signature, body=list(body))), timeout)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(f"{member}: {reply.error_name}")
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
        await self.call(path, "org.bluez.GattManager1", "RegisterApplication", "oa{sv}", [APP, {}])
        await self.call(path, "org.bluez.LEAdvertisingManager1", "RegisterAdvertisement",
                        "oa{sv}", [ADVERT, {}])
        await self.call(path, "org.bluez.Adapter1", "SetDiscoveryFilter", "a{sv}", [{
            "Transport": Variant("s", "le"), "UUIDs": Variant("as", [SERVICE])}])
        self.active = True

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
        await self.quietly(self.adapter, "org.bluez.Adapter1", "StopDiscovery")
        await self.quietly(self.adapter, "org.bluez.LEAdvertisingManager1",
                           "UnregisterAdvertisement", "o", [ADVERT])
        await self.quietly(self.adapter, "org.bluez.GattManager1", "UnregisterApplication", "o", [APP])

    # ---- meeting a peer -----------------------------------------------------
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

    def seen_today(self, peer):
        record = read_json(self.folder / "seen.json", {})
        return record.get(peer) == time.strftime("%Y-%m-%d")

    def deliver(self, peer, data):
        inbox = self.folder / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        if len(list(inbox.iterdir())) < 200:
            tmp = inbox / f".{peer}.tmp"
            tmp.write_bytes(data)
            os.replace(tmp, inbox / f"{peer}.{time.strftime('%Y-%m-%d')}.card")
        record = read_json(self.folder / "seen.json", {})
        today = time.strftime("%Y-%m-%d")
        record = {k: v for k, v in record.items() if v == today}
        record[peer] = today
        write_json(self.folder / "seen.json", record)
        if self.on_visitor:
            self.on_visitor(len(record))         # only today's people are kept

    def turn_away(self, peer):
        """Tell the cafe a blocked person came by, once a day, for the doorman."""
        today = time.strftime("%Y-%m-%d")
        record = {k: v for k, v in read_json(self.folder / "turned.json", {}).items() if v == today}
        if peer in record:
            return
        record[peer] = today
        write_json(self.folder / "turned.json", record)
        inbox = self.folder / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / f"{peer}.{today}.turned").touch()

    async def meet(self, device):
        try:
            await self.call(device, "org.bluez.Device1", "Connect")
            chars = await self.characteristics(device)
            await self.call(chars[HELLO], "org.bluez.GattCharacteristic1", "WriteValue", "aya{sv}",
                            [self.id.encode(), {}])
            head = json.loads(await self.read(chars[HEADER]))
            peer, size = str(head["id"]), int(head["size"])
            if (not peer.isalnum() or len(peer) != 16 or not 64 < size <= card.MAX_CARD
                    or peer == self.id):
                return True
            if peer in self.blocked():
                self.turn_away(peer)        # their card is never read
                return True
            if self.seen_today(peer):
                return True
            data = b""
            for i in range((size + card.PIECE - 1) // card.PIECE):
                data += await self.read(chars[chunk_uuid(i)])
            if len(data) != size or hashlib.sha256(data).hexdigest() != head["sha256"]:
                raise ValueError("damaged")
            if card.parse(data)["id"] != peer:
                raise ValueError("wrong sender")
            self.deliver(peer, data)
            return True
        except Exception as e:      # a peer must never be able to stop the helper
            print(f"pass failed: {type(e).__name__}: {e}", flush=True)
            return False
        finally:
            try:
                known = (await self.objects()).get(device, {}).get("org.bluez.Device1", {})
                if not ("Paired" in known and known["Paired"].value):
                    await self.quietly(device, "org.bluez.Device1", "Disconnect")
                    await self.quietly(self.adapter, "org.bluez.Adapter1", "RemoveDevice", "o", [device])
            except Exception:
                pass

    # ---- main loop ----------------------------------------------------------
    def status(self, state):
        write_json(self.root / "status.json", {"state": state, "bluetooth": self.radio, "at": time.time()})

    async def step(self):
        # whoever opened the game last; or the same place with a new key, after an import
        folder = family.active_folder(self.root) if self.family else self.folder
        if folder != self.folder or card.public_bytes(card.load_key(folder / "key")) != card.public_bytes(self.key):
            await self.stop()
            self.adopt(folder)
            self.tried.clear()          # a new card: meet people nearby again
        self.reload()
        if not self.wanted():
            await self.stop()
            await self.check_radio()
            self.status("OFF")
            return
        if not await self.bluetooth_ready():
            await self.stop()
            self.status("BLUETOOTH BLOCKED" if self.denied else "BLUETOOTH OFF")
            return
        if not self.active:
            await self.start()
        if time.monotonic() - self.built > 60 or (self.folder / "card.dirty").exists():
            (self.folder / "card.dirty").unlink(missing_ok=True)
            self.build_card()
        self.status("ON")
        try:
            await self.call(self.adapter, "org.bluez.Adapter1", "StartDiscovery")
        except RuntimeError as e:
            if "InProgress" not in str(e):
                raise
        for path, faces in (await self.objects()).items():
            device = faces.get("org.bluez.Device1")
            if not device or "RSSI" not in device or "UUIDs" not in device:
                continue
            if SERVICE not in device["UUIDs"].value:
                continue
            if time.monotonic() - self.tried.get(path, -1e9) < AGAIN_AFTER:
                continue
            await asyncio.sleep(random.uniform(0, min(2, TICK)))  # avoid meeting head-on
            done = await self.meet(path)
            # a failed attempt is worth another go in about a minute
            self.tried[path] = time.monotonic() - (0 if done else max(0, AGAIN_AFTER - 60))
        if len(self.tried) > 500:
            self.tried.clear()

    async def run(self):
        self.export()
        while True:
            try:
                await self.step()
            except Exception as e:  # Bluetooth off, adapter gone, BlueZ restarted
                print(f"passing paused: {type(e).__name__}: {e}", flush=True)
                await self.stop()
                await self.check_radio()
                self.status("NO BLUETOOTH")
                await asyncio.sleep(TICK * 4)
            await asyncio.sleep(TICK)


async def remind(folder_of):
    """Calendar plans come due while the cafe is closed too."""
    while True:
        try:
            folder = folder_of()
            # a few seconds' grace, so an open cafe tells you itself, in the game too
            for plan in plans.due(folder, datetime.datetime.now() - datetime.timedelta(seconds=15)):
                if awards.sound_on(data_dir()):
                    awards.ring(folder, again_after=0)
                long = clock.long_form(read_json(folder / "cafe.json", {}).get("clock", "auto"))
                when = clock.text(long, plans.moment(plan["at"]).timetuple())
                awards.pop_up(f"{when}  {plan['text']}", "Deckpass reminder")
        except Exception as e:      # a bad file must never stop the passing
            print(f"reminder: {type(e).__name__}: {e}", flush=True)
        await asyncio.sleep(20)


async def serve():
    helper = None
    try:
        bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        helper = Helper(bus, family.active_folder(data_dir()), root=data_dir())
        quit_asked = asyncio.Event()
        tray = Tray(helper, quit_asked.set)
        helper.on_visitor = tray.notify
        tasks = [asyncio.ensure_future(helper.run()), asyncio.ensure_future(tray.run()),
                 asyncio.ensure_future(remind(lambda: family.active_folder(data_dir())))]
        await quit_asked.wait()             # "Quit" in the tray menu
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        if helper:
            await helper.stop()
            helper.status("OFF")


def main():
    lock = single_instance(data_dir(), "helper.lock")
    try:
        asyncio.run(serve())
    finally:
        lock.close()


if __name__ == "__main__":
    main()
