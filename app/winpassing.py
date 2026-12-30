"""The background helper on Windows: the same passing as Linux, over Windows' Bluetooth.

Both ends meet in the middle. A Windows player and a Linux player offer and look for the same service
and take the same three steps, so either can pass the other. Only ever imported on Windows.
"""
import asyncio
import sys
import time
import uuid

from bleak import BleakClient, BleakScanner
from winrt.windows.devices.bluetooth import BluetoothAdapter, BluetoothError
from winrt.windows.devices.bluetooth.genericattributeprofile import (
    GattCharacteristicProperties, GattLocalCharacteristicParameters, GattProtectionLevel, GattServiceProvider,
    GattServiceProviderAdvertisingParameters, GattWriteOption)
from winrt.windows.devices.radios import RadioAccessStatus, RadioState
from winrt.windows.storage.streams import DataReader, DataWriter

import card
import debuglog
import family
import passcore
from passcore import HEADER, HELLO, SERVICE, TICK, chunk_uuid
from store import data_dir, single_instance
from wintray import Tray

NOT_PERMITTED = 0x02            # the standard Bluetooth answer: you may not read that
LOOK_FOR = 4.0                  # seconds of listening for others at a time


def buffer(data):
    writer = DataWriter()
    writer.write_bytes(data)
    return writer.detach_buffer()


def contents(held):
    out = bytearray(held.length)
    if out:
        DataReader.from_buffer(held).read_bytes(out)
    return bytes(out)


class Helper(passcore.Passer):
    def __init__(self, folder, home=None, root=None):
        super().__init__(folder, home, root)
        self.loop, self.provider, self.radio_switch = None, None, None

    # ---- the radio ----------------------------------------------------------
    async def find_adapter(self):
        """The adapter, or None where this PC has no Bluetooth that can do both halves."""
        adapter = await BluetoothAdapter.get_default_async()
        if adapter is None or not adapter.is_low_energy_supported:
            return None
        self.radio_switch = await adapter.get_radio_async()
        return adapter

    async def check_radio(self):
        try:
            found = await self.find_adapter()
            self.radio = bool(found) and self.radio_switch.state == RadioState.ON
        except Exception:
            self.radio = False

    async def bluetooth_ready(self):
        """Is Bluetooth on? Switch it on only if you asked for that in the tray."""
        adapter = await self.find_adapter()
        if adapter is None:
            raise RuntimeError("NO BLUETOOTH FOUND")
        self.adapter = adapter
        on = self.radio_switch.state == RadioState.ON
        self.denied = False
        if not on and (self.root / "bluetooth-on").exists():
            answer = await self.radio_switch.set_state_async(RadioState.ON)
            on = answer == RadioAccessStatus.ALLOWED
            self.denied = not on
        self.radio = on
        return on

    async def turn_on(self):
        try:
            await self.bluetooth_ready()
        except Exception as e:
            print(f"could not switch Bluetooth on: {type(e).__name__}: {e}", flush=True)

    # ---- being found: our service ------------------------------------------
    def requested(self, handle):
        """Windows calls on its own threads: hand each request to ours, holding it open meanwhile."""
        def on_request(_, args):
            deferral = args.get_deferral()

            async def answer():
                try:
                    await handle(args.session.device_id.id, await args.get_request_async())
                except Exception as e:      # a peer must never be able to stop the helper
                    print(f"request failed: {type(e).__name__}: {e}", flush=True)
                finally:
                    deferral.complete()

            asyncio.run_coroutine_threadsafe(answer(), self.loop)
        return on_request

    async def said_hello(self, device, request):
        self.hello(device, contents(request.value))
        if request.option == GattWriteOption.WRITE_WITH_RESPONSE:
            request.respond()

    def reader(self, data):
        give = self.serve(data)

        async def read(device, request):
            value = give(device)
            if value is None:
                request.respond_with_protocol_error(NOT_PERMITTED)
            else:
                request.respond_with_value(buffer(value[request.offset:]))
        return read

    async def add(self, service, name, flags, handle):
        parameters = GattLocalCharacteristicParameters()
        parameters.characteristic_properties = flags
        parameters.read_protection_level = GattProtectionLevel.PLAIN
        parameters.write_protection_level = GattProtectionLevel.PLAIN
        made = await service.create_characteristic_async(uuid.UUID(name), parameters)
        if made.error != BluetoothError.SUCCESS:
            raise RuntimeError(f"Bluetooth: {made.error}")
        adding = (made.characteristic.add_write_requested if flags == GattCharacteristicProperties.WRITE
                  else made.characteristic.add_read_requested)
        adding(self.requested(handle))

    async def build_service(self):
        made = await GattServiceProvider.create_async(uuid.UUID(SERVICE))
        if made.error != BluetoothError.SUCCESS:
            raise RuntimeError(f"Bluetooth: {made.error}")
        provider = made.service_provider
        await self.add(provider.service, HELLO, GattCharacteristicProperties.WRITE, self.said_hello)
        await self.add(provider.service, HEADER, GattCharacteristicProperties.READ, self.reader(self.header))
        for i in range(card.PIECES):
            piece = lambda i=i: self.card[i * card.PIECE:(i + 1) * card.PIECE]
            await self.add(provider.service, chunk_uuid(i), GattCharacteristicProperties.READ, self.reader(piece))
        return provider

    async def start(self):
        self.loop = asyncio.get_running_loop()
        self.build_card()
        self.provider = await self.build_service()
        # some adapters can look but cannot be found; they still pick up everyone who can
        if self.adapter.is_peripheral_role_supported:
            how = GattServiceProviderAdvertisingParameters()
            how.is_discoverable = how.is_connectable = True
            self.provider.start_advertising_with_parameters(how)
        self.active = True

    async def stop(self):
        if not self.active:
            return
        self.active = False
        self.allowed.clear()
        try:
            self.provider.stop_advertising()
        except OSError:
            pass
        self.provider = None

    # ---- finding others -----------------------------------------------------
    async def meet(self, device):
        try:
            async with BleakClient(device, timeout=20) as link:
                async def write(name, value):
                    await link.write_gatt_char(name, value, response=True)

                async def read(name):
                    return bytes(await link.read_gatt_char(name))

                return await asyncio.wait_for(self.exchange(device.address, write, read), 60)
        except Exception as e:
            self.note(f"PASS = FALSE at step '{self.stage}': {type(e).__name__}: {e}")
            return False

    scanned = -1e9
    reported = None

    async def look(self):
        found = await BleakScanner.discover(timeout=max(1.0, min(LOOK_FOR, TICK * 2)), service_uuids=[SERVICE])
        if debuglog.on() and time.monotonic() - self.scanned >= 60:     # once a minute, for DEBUG MODE
            self.scanned = time.monotonic()
            if len(found) != self.reported:     # written down only when it has changed
                self.reported = len(found)
                self.note(f"scan: {len(found)} running Deckpass in range", False)
                if not found:
                    self.note("PASS = FALSE: no other Deckpass seen", False)
        for device in found:
            if self.due_again(device.address):
                self.note("found another Deckpass nearby, connecting")
                await self.met(device.address, lambda device=device: self.meet(device))

    def export(self):
        """Nothing to set up until Bluetooth is on."""


async def make():
    return Helper(family.active_folder(data_dir()), root=data_dir())


def main():
    lock = single_instance(data_dir(), "helper.lock")
    try:        # no console and no journal on Windows: keep what went wrong where it can be found
        sys.stdout = sys.stderr = open(data_dir() / "passing.log", "w", encoding="utf-8", buffering=1)
    except OSError:
        pass
    try:
        asyncio.run(passcore.serve(make, Tray))
    finally:
        lock.close()
