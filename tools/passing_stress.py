#!/usr/bin/env python3
"""Stress test for passing: two real passing helpers meet through a pretend Bluetooth.

    python3 tools/passing_stress.py            # needs dbus-daemon, and what the app needs
    python3 tools/passing_stress.py 500 7      # 500 rounds over a bad link, random seed 7

The helpers, the cards and the D-Bus calls are the game's own (app/passing.py, app/passcore.py).
Only BlueZ and the radio are pretend, on a private bus. So a pass here shows the game's side
works; it says NOTHING about real Bluetooth hardware, which is where passing still fails.
Saves go to a temporary folder. Your own Deckpass data is not touched.
"""
import asyncio
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = tempfile.mkdtemp(prefix="deckpass-stress-")
os.environ.update(XDG_DATA_HOME=HOME, DECKPASS_TICK="0", DECKPASS_AGAIN_AFTER="0")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from dbus_fast import Message, MessageType, Variant      # noqa: E402
from dbus_fast.aio import MessageBus                     # noqa: E402

import card                                              # noqa: E402
import passcore                                          # noqa: E402
import passing                                           # noqa: E402

ADAPTER = "/org/bluez/hci0"


class Radio:
    """A pretend org.bluez. Each helper sees its own adapter, and the others as nearby devices."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.helpers = {}       # bus name -> {"label", "app": its GATT paths, "advert": bool}
        self.connected = set()  # (caller, other)
        self.drop = 0.0         # chance any one radio operation fails
        self.damage = 0.0       # chance a piece of a card arrives altered
        self.calls = []

    async def start(self, address):
        self.bus = await MessageBus(bus_address=address).connect()
        self.bus.add_message_handler(self.handle)
        await self.bus.request_name("org.bluez")

    def join(self, helper, label):
        self.helpers[helper.bus.unique_name] = {"label": label, "app": {}, "advert": False}

    def restart(self):
        """bluetoothd restarted: everything registered with it is forgotten."""
        for one in self.helpers.values():
            one["app"], one["advert"] = {}, False
        self.connected.clear()

    def path_for(self, name):
        return f"{ADAPTER}/dev_{self.helpers[name]['label']}"

    def handle(self, message):
        if (message.message_type != MessageType.METHOD_CALL or message.sender not in self.helpers
                or message.interface == "org.freedesktop.DBus.Peer"):
            return None
        asyncio.ensure_future(self.answer(message))
        return True

    def objects(self, me):
        found = {ADAPTER: {"org.bluez.Adapter1": {"Powered": Variant("b", True)},
                           "org.bluez.GattManager1": {},
                           "org.bluez.LEAdvertisingManager1":
                               {"ActiveInstances": Variant("y", int(self.helpers[me]["advert"]))}}}
        for other, one in self.helpers.items():
            if other == me or not one["advert"]:
                continue
            device = self.path_for(other)
            found[device] = {"org.bluez.Device1": {"RSSI": Variant("n", -self.rng.randint(40, 90)),
                                                   "UUIDs": Variant("as", [passing.SERVICE])}}
            if (me, other) in self.connected:
                for path, faces in one["app"].items():
                    if "org.bluez.GattCharacteristic1" in faces:
                        found[device + path[len(passing.APP):]] = {
                            "org.bluez.GattCharacteristic1": faces["org.bluez.GattCharacteristic1"]}
        return found

    async def relay(self, me, message):
        """A read or write on the other device's characteristic."""
        for other in self.helpers:
            prefix = self.path_for(other) + "/"
            if other != me and message.path.startswith(prefix):
                break
        else:
            raise RuntimeError("no such device")
        if (me, other) not in self.connected or self.rng.random() < self.drop:
            self.connected.discard((me, other))
            raise RuntimeError("link lost")
        options = {"device": Variant("o", self.path_for(me))}
        body = [options] if message.member == "ReadValue" else [message.body[0], options]
        reply = await self.bus.call(Message(
            destination=other, path=f"{passing.APP}/{message.path[len(prefix):]}",
            interface="org.bluez.GattCharacteristic1", member=message.member,
            signature="a{sv}" if message.member == "ReadValue" else "aya{sv}", body=body))
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.error_name)
        if message.member == "ReadValue" and len(reply.body[0]) > 200 and self.rng.random() < self.damage:
            data = bytearray(reply.body[0])
            data[self.rng.randrange(len(data))] ^= 0xFF
            return "ay", [bytes(data)]
        return reply.signature, reply.body

    async def answer(self, m):
        me, signature, body = m.sender, "", []
        self.calls.append((self.helpers[me]["label"], m.member))
        try:
            if m.member == "GetManagedObjects":
                signature, body = "a{oa{sa{sv}}}", [self.objects(me)]
            elif m.member == "RegisterApplication":
                tree = await self.bus.call(Message(destination=me, path=m.body[0], member="GetManagedObjects",
                                                   interface="org.freedesktop.DBus.ObjectManager"))
                self.helpers[me]["app"] = tree.body[0]
            elif m.member == "UnregisterApplication":
                self.helpers[me]["app"] = {}
            elif m.member in ("RegisterAdvertisement", "UnregisterAdvertisement"):
                self.helpers[me]["advert"] = m.member == "RegisterAdvertisement"
            elif m.member == "Connect":
                if self.rng.random() < self.drop:
                    raise RuntimeError("could not connect")
                for other in self.helpers:
                    if other != me and self.path_for(other) == m.path:
                        self.connected.add((me, other))
            elif m.member in ("Disconnect", "RemoveDevice"):
                gone = m.path if m.member == "Disconnect" else m.body[0]
                self.connected -= {pair for pair in self.connected if pair[0] == me and self.path_for(pair[1]) == gone}
            elif m.member in ("ReadValue", "WriteValue"):
                signature, body = await self.relay(me, m)
        except RuntimeError as error:
            await self.bus.send(Message.new_error(m, "org.bluez.Error.Failed", str(error)))
            return
        await self.bus.send(Message.new_method_return(m, signature, body))


fails = []


def check(good, label):
    print(("  ok    " if good else "  FAIL  ") + label)
    if not good:
        fails.append(label)


def arrivals(helper):
    """The cards this helper has been given, checked."""
    return [card.parse(path.read_bytes()) for path in sorted((helper.folder / "inbox").glob("*.card"))]


def forget(helper):
    """As if tomorrow: no one has been met, nothing has arrived."""
    helper.tried.clear()
    helper.allowed.clear()
    (helper.folder / "seen.json").unlink(missing_ok=True)
    (helper.folder / "turned.json").unlink(missing_ok=True)
    for path in (helper.folder / "inbox").glob("*"):
        path.unlink()


async def make(address, radio, label, name):
    folder = Path(HOME) / label
    folder.mkdir(exist_ok=True)
    helper = passing.Helper(await MessageBus(bus_address=address).connect(), folder)
    helper.me.data.update(done=True, name=name, passing="always")
    helper.me.save()
    helper.note = lambda text, out_loud=True: None
    helper.export()
    radio.join(helper, label)
    return helper


async def run(address, rounds, seed):
    radio = Radio(seed)
    await radio.start(address)
    a, b = await make(address, radio, "A", "STRESS A"), await make(address, radio, "B", "STRESS B")
    both = ((a, b), (b, a))

    async def meet():
        await a.step()
        await b.step()

    def fresh():
        forget(a)
        forget(b)

    print("1. a clean link")
    await meet()
    await meet()
    for me, them in both:
        got = arrivals(me)
        check(len(got) == 1 and got[0]["id"] == them.id, f"{me.me.data['name']} received the other's card, intact")

    print("2. the same person again today")
    before = sum(1 for _, member in radio.calls if member == "ReadValue")
    await meet()
    reads = sum(1 for _, member in radio.calls if member == "ReadValue") - before
    check(reads == 2 and len(arrivals(a)) == 1, "only the header is read, nothing arrives twice")

    print(f"3. a bad link, {rounds} rounds (seed {seed}): 3 operations in 100 fail, some data is altered")
    radio.drop, radio.damage = 0.03, 0.01
    passed, wrong, crashed = 0, 0, ""
    started = time.monotonic()
    for _ in range(rounds):
        fresh()
        try:
            await meet()
        except Exception as error:      # nothing a radio does may stop the helper
            crashed = f"{type(error).__name__}: {error}"
            break
        for me, them in both:
            got = arrivals(me)
            passed += len(got)
            wrong += sum(1 for one in got if one["id"] != them.id)
    check(not crashed, "the helpers never stopped" + (f" ({crashed})" if crashed else ""))
    check(not wrong, "no damaged or wrong card was ever accepted")
    check(passed > rounds // 4, f"{passed} of {rounds * 2} cards got through in {time.monotonic() - started:.0f} s")

    print("4. every piece altered")
    radio.drop, radio.damage = 0.0, 1.0
    fresh()
    await meet()
    check(not arrivals(a) and not arrivals(b), "nothing is accepted")
    radio.damage = 0.0

    print("5. one blocks the other")
    fresh()
    blocked = a.blocked
    a.blocked = lambda: {b.id}
    await meet()
    await meet()
    check(not arrivals(a), "the blocked person's card is never taken")
    check(not arrivals(b), "and they are not given ours")
    a.blocked = blocked

    print("6. passing switched off on one side")
    fresh()
    b.me.data["passing"] = "off"
    b.me.save()
    await b.step()                  # the helper notices within a few seconds, and stops
    await meet()
    await meet()
    check(not arrivals(a) and not arrivals(b), "no card moves either way")
    b.me.data["passing"] = "always"
    b.me.save()

    print("7. the Bluetooth service restarts")
    fresh()
    await meet()
    radio.restart()
    fresh()
    for _ in range(4):
        await meet()
    check(all(one["advert"] for one in radio.helpers.values()), "both are advertising again")
    check(len(arrivals(a)) == 1 and len(arrivals(b)) == 1, "and pass each other again")

    print("8. the signal keeps being dropped")
    now = time.monotonic()
    a.fell, a.drops = now - 1000, 0
    waits = [a.back_off() for _ in range(6)]
    check(waits == [0, 15, 30, 60, 120, 120], f"each retry waits longer: {waits}")

    for bus in (a.bus, b.bus, radio.bus):
        bus.disconnect()
        await bus.wait_for_disconnect()


async def main():
    numbers = [int(word) for word in sys.argv[1:3]]
    rounds, seed = (numbers + [100, 1][len(numbers):])[:2]
    daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"],
                              stdout=subprocess.PIPE, text=True)
    try:
        await run(daemon.stdout.readline().strip(), rounds, seed)
    finally:
        daemon.terminate()
        daemon.wait()
    print(f"\n{len(fails)} failed" if fails else "\nAll passed (on a pretend radio).")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
