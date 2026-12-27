#!/usr/bin/env python3
"""Throwaway Bluetooth LE passing test for Deckpass. Not part of the app.

Each device advertises a test service and looks for the same one. When it finds
a peer it says who it is, reads a made-up card and picture in pieces, and checks
the picture arrived intact. Uses BlueZ over the system D-Bus.
"""
import asyncio
import hashlib
import json
import os
import random
import secrets
import time
from pathlib import Path

from dbus_fast import BusType, DBusError, Message, MessageType, PropertyAccess, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, dbus_property, method

BASE = "6f1d{:04x}-9c1b-4e0a-b7d3-dec4a55c0001"
SERVICE = BASE.format(0)
HELLO = BASE.format(1)          # reader writes its test ID here
HEADER = BASE.format(2)         # JSON: test ID, picture size and hash
PIECE = 500                     # a characteristic holds at most 512 bytes
PIECES = 12
PICTURE_SIZE = PIECE * PIECES   # about the size of a small avatar
AGAIN_AFTER = int(os.environ.get("BTTEST_AGAIN_AFTER", "60"))

STATE = Path(os.environ.get("BTTEST_STATE",
                            Path.home() / ".local/share/deckpass-bttest"))
APP = "/org/deckpass/bttest"
ADVERT = APP + "/advert"


def chunk_uuid(i):
    return BASE.format(0x100 + i)


def log(text):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + text
    print(line, flush=True)
    with open(STATE / "log.txt", "a") as f:
        f.write(line + "\n")


def my_id():
    path = STATE / "id"
    if not path.exists():
        path.write_text(secrets.token_hex(4))
    return path.read_text().strip()


def blocked():
    path = STATE / "blocked"
    return set(path.read_text().split()) if path.exists() else set()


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
        log("advert released by the system")


class Helper:
    def __init__(self, bus):
        self.bus = bus
        self.id = my_id()
        self.picture = secrets.token_bytes(PICTURE_SIZE)
        self.header = json.dumps({
            "v": 1, "id": self.id, "size": PICTURE_SIZE,
            "sha256": hashlib.sha256(self.picture).hexdigest()}).encode()
        self.allowed = set()    # readers that said hello and are not blocked
        self.done = {}          # device path -> time of last attempt
        self.results = 0

    # ---- our side of the card -------------------------------------------
    def hello(self, device, value):
        peer = value.decode("ascii", "replace")[:8]
        if peer in blocked():
            self.allowed.discard(device)
            log(f"refused blocked peer {peer}")
        else:
            self.allowed.add(device)

    def guarded(self, data):
        return lambda device: data if device in self.allowed else None

    def export(self):
        self.bus.export(APP + "/service0", Service())
        chars = [Characteristic(HELLO, ["write"], write=self.hello),
                 Characteristic(HEADER, ["read"], read=self.guarded(self.header))]
        for i in range(PIECES):
            part = self.picture[i * PIECE:(i + 1) * PIECE]
            chars.append(Characteristic(chunk_uuid(i), ["read"],
                                        read=self.guarded(part)))
        for n, char in enumerate(chars):
            self.bus.export(f"{APP}/service0/char{n}", char)
        self.bus.export(ADVERT, Advert())

    # ---- talking to BlueZ -----------------------------------------------
    async def call(self, path, interface, member, signature="", body=(),
                   timeout=20):
        reply = await asyncio.wait_for(self.bus.call(Message(
            destination="org.bluez", path=path, interface=interface,
            member=member, signature=signature, body=list(body))), timeout)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(f"{member}: {reply.error_name} {reply.body[:1]}")
        return reply.body

    async def objects(self):
        body = await self.call("/", "org.freedesktop.DBus.ObjectManager",
                               "GetManagedObjects")
        return body[0]

    async def setup(self):
        for path, faces in (await self.objects()).items():
            if ("org.bluez.GattManager1" in faces
                    and "org.bluez.LEAdvertisingManager1" in faces):
                self.adapter = path
                break
        else:
            raise RuntimeError("no Bluetooth adapter that can advertise")
        await self.call(self.adapter, "org.freedesktop.DBus.Properties", "Set",
                        "ssv", ["org.bluez.Adapter1", "Powered",
                                Variant("b", True)])
        self.export()
        await self.call(self.adapter, "org.bluez.GattManager1",
                        "RegisterApplication", "oa{sv}", [APP, {}])
        await self.call(self.adapter, "org.bluez.LEAdvertisingManager1",
                        "RegisterAdvertisement", "oa{sv}", [ADVERT, {}])
        await self.call(self.adapter, "org.bluez.Adapter1",
                        "SetDiscoveryFilter", "a{sv}", [{
                            "Transport": Variant("s", "le"),
                            "UUIDs": Variant("as", [SERVICE])}])
        await self.scan()
        log(f"ready as {self.id}: advertising and scanning")

    async def scan(self):
        try:
            await self.call(self.adapter, "org.bluez.Adapter1",
                            "StartDiscovery")
        except RuntimeError as e:
            if "InProgress" not in str(e):
                raise

    # ---- reading a peer's card ------------------------------------------
    async def characteristics(self, device):
        for _ in range(40):
            found = {}
            for path, faces in (await self.objects()).items():
                char = faces.get("org.bluez.GattCharacteristic1")
                if char and path.startswith(device + "/"):
                    found[char["UUID"].value] = path
            if HELLO in found and chunk_uuid(PIECES - 1) in found:
                return found
            await asyncio.sleep(0.25)
        raise RuntimeError("the peer's test service did not appear")

    async def read(self, path):
        body = await self.call(path, "org.bluez.GattCharacteristic1",
                               "ReadValue", "a{sv}", [{}])
        return bytes(body[0])

    async def meet(self, device, rssi):
        start = time.monotonic()
        try:
            await self.call(device, "org.bluez.Device1", "Connect")
            chars = await self.characteristics(device)
            await self.call(chars[HELLO], "org.bluez.GattCharacteristic1",
                            "WriteValue", "aya{sv}", [self.id.encode(), {}])
            header = json.loads(await self.read(chars[HEADER]))
            peer = str(header["id"])[:8]
            if not peer.isalnum() or header["size"] != PICTURE_SIZE:
                raise RuntimeError("unexpected card")
            if peer in blocked():
                log(f"found blocked peer {peer}: card not read")
                return
            picture = b""
            for i in range(PIECES):
                picture += await self.read(chars[chunk_uuid(i)])
            intact = hashlib.sha256(picture).hexdigest() == header["sha256"]
            self.results += intact
            log(f"{'PASS' if intact else 'DAMAGED'} peer {peer}, "
                f"{len(picture)} bytes in {time.monotonic() - start:.1f}s, "
                f"signal {rssi}")
        except Exception as e:  # a test tool: record every failure, carry on
            log(f"failed after {time.monotonic() - start:.1f}s, "
                f"signal {rssi}: {type(e).__name__}: {e}")
        finally:
            known = (await self.objects()).get(device, {}).get(
                "org.bluez.Device1", {})
            if "Paired" in known and known["Paired"].value:
                return      # never unpair something the owner set up
            for path, face, member, sig, body in (
                    (device, "org.bluez.Device1", "Disconnect", "", []),
                    (self.adapter, "org.bluez.Adapter1", "RemoveDevice", "o",
                     [device])):
                try:
                    await self.call(path, face, member, sig, body)
                except Exception:
                    pass

    async def run(self):
        await self.setup()
        last = time.time()
        beat = last
        while True:
            now = time.time()
            if now - last > 30:
                log(f"gap of {now - last:.0f}s (sleep?), scanning again")
            last = now
            if now - beat >= 600:
                log(f"still running, {self.results} passes so far")
                beat = now
            await self.scan()
            for path, faces in (await self.objects()).items():
                device = faces.get("org.bluez.Device1")
                if not device or "RSSI" not in device:
                    continue
                uuids = device.get("UUIDs")
                if not uuids or SERVICE not in uuids.value:
                    continue
                if time.monotonic() - self.done.get(path, -1e9) < AGAIN_AFTER:
                    continue
                # both sides find each other; wait a random moment so they
                # are less likely to connect at the same instant
                await asyncio.sleep(random.uniform(0, 2))
                await self.meet(path, device["RSSI"].value)
                self.done[path] = time.monotonic()
            await asyncio.sleep(2)


async def main():
    STATE.mkdir(parents=True, exist_ok=True)
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    try:
        await Helper(bus).run()
    except Exception as e:
        log(f"stopped: {type(e).__name__}: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
