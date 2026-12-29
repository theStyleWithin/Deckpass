"""The passing itself, the same on every system: the card, the rules, the visitors.

passing.py talks to Linux's Bluetooth, winpassing.py to Windows'. They speak to each other: the same
service, the same steps (hello, header, then the card in pieces).
"""
import asyncio
import datetime
import hashlib
import json
import os
import random
import time
import traceback
from pathlib import Path

import card
import debuglog
import state
import awards
import clock
import plans
import family
import games
import hardware
import pottery
import recipes
from me import Me
from store import data_dir, read_json, write_json

BASE = "dec4{:04x}-9c1b-4e0a-b7d3-0a55c0ffee01"
SERVICE, HELLO, HEADER = BASE.format(0), BASE.format(1), BASE.format(2)
AGAIN_AFTER = float(os.environ.get("DECKPASS_AGAIN_AFTER", "600"))
TICK = float(os.environ.get("DECKPASS_TICK", "3"))


def chunk_uuid(i):
    return BASE.format(0x100 + i)


class Passer:
    """Who to pass as, what goes on the card and what to do with theirs. A subclass talks to the radio."""

    def __init__(self, folder, home=None, root=None):
        self.home = home
        # root holds what belongs to the whole device; folder is one profile's
        self.root, self.family = Path(root or folder), root is not None
        self.adopt(folder)
        self.allowed = {}       # their device -> peer id that said hello
        self.tried = {}         # their device -> monotonic time
        self.adapter, self.active, self.denied = None, False, False
        self.radio = False       # is Bluetooth on, for the tray light
        self.on_visitor = None   # told how many have arrived today
        self.stage = "connect"   # how far the latest meeting got, for DEBUG MODE
        self.debugging, self.said_state = False, None
        self.drops, self.resume, self.fell = 0, 0.0, -1e9     # signal lost, and how long to leave it

    def note(self, message, out_loud=True):
        if out_loud:
            print(message, flush=True)
        debuglog.log("helper", message)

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
        cafe = record = pots = None
        adult = d["role"] != "child" and not d["child"]
        if adult and (d["share_cafe"] or d["share_record"] or d["share_pots"]):
            saved = read_json(self.folder / "cafe.json", {})
            if isinstance(saved, dict) and isinstance(saved.get("pieces"), list):
                try:
                    kept = state.cleaned(saved)
                    cafe = state.pack(kept) if d["share_cafe"] else None
                    record = awards.record(kept) if d["share_record"] else None
                    pots = pottery.pack(kept["pottery"]) if d["share_pots"] else None
                except (KeyError, TypeError, ValueError, AttributeError):
                    pass
        self.card = card.build(self.key, d["name"], d["status"], picture, last, favorites, most, *shown, bring=recipes.mine(self.id),
                               look=d.get("avatar"), cafe=cafe, record=record, pots=pots)
        self.built = time.monotonic()

    def header(self):
        return json.dumps({"v": card.VERSION, "id": self.id, "size": len(self.card),
                           "sha256": hashlib.sha256(self.card).hexdigest()}).encode()

    def hello(self, device, value):
        peer = value.decode("ascii", "replace")[:16]
        if self.active and peer.isalnum() and peer not in self.blocked():
            self.allowed[device] = peer
            self.note("another Deckpass connected to us and said hello", False)
        else:
            self.note("turned away a hello (blocked, unreadable or passing off)", False)
            self.allowed.pop(device, None)

    def serve(self, data):
        return lambda device: data() if self.active and device in self.allowed else None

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

    async def exchange(self, device, write, read):
        """Meet someone who is connected: say who we are, then read their card.

        write(uuid, bytes) and read(uuid) are the radio's. True if this need not be tried again soon.
        """
        self.stage = "saying hello"
        await write(HELLO, self.id.encode())
        self.stage = "reading their header"
        head = json.loads(await read(HEADER))
        peer, size = str(head["id"]), int(head["size"])
        if (not peer.isalnum() or len(peer) != 16 or not 64 < size <= card.MAX_CARD
                or peer == self.id):
            if peer == self.id:
                self.note("PASS = FALSE: that is a copy of this profile (restored from a backup?)")
            else:
                self.note("PASS = FALSE: their header was not valid")
            return True
        if peer in self.blocked():
            self.turn_away(peer)        # their card is never read
            self.note("PASS = FALSE: they are blocked here")
            return True
        if self.seen_today(peer):
            self.note("PASS = FALSE (nothing new): already passed this person today")
            return True
        data = b""
        self.stage = f"reading their card, {size} bytes"
        for i in range((size + card.PIECE - 1) // card.PIECE):
            data += await read(chunk_uuid(i))
        self.stage = "checking their card"
        if len(data) != size or hashlib.sha256(data).hexdigest() != head["sha256"]:
            raise ValueError("damaged")
        if card.parse(data)["id"] != peer:
            raise ValueError("wrong sender")
        self.deliver(peer, data)
        self.note("PASS = TRUE: their card is in")
        return True

    # ---- main loop ----------------------------------------------------------
    def status(self, state):
        debugging = debuglog.on()
        if debugging and not self.debugging:
            self.note(debuglog.header(), False)
            self.said_state = None
        self.debugging = debugging
        said = state, self.radio
        if debugging and said != self.said_state:
            self.said_state = said
            paused = " (paused from the tray)" if (self.root / "paused").exists() else ""
            self.note(f"passing is {state}, Bluetooth {'on' if self.radio else 'off'}, "
                      f"setting {self.me.data['passing']}{paused}, set up {bool(self.me.data['done'])}", False)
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
        why = self.active and await self.lapsed()
        if why:     # everything down, scan first, then up again: never re-registered under a running scan
            wait = self.back_off()
            self.note(f"Bluetooth forgot us ({why}): starting over" + (f" in {wait} s" if wait else ""))
            await self.stop()
        if not self.active and time.monotonic() < self.resume:
            self.status("NO BLUETOOTH")             # true for now: nothing is going out
            return
        if not self.active:
            await self.start()
            self.note("passing on: advertising and looking")
        if time.monotonic() - self.built > 60 or (self.folder / "card.dirty").exists():
            (self.folder / "card.dirty").unlink(missing_ok=True)
            self.build_card()
        self.status("ON")
        await self.look()
        if len(self.tried) > 500:
            self.tried.clear()

    async def lapsed(self):
        """Why the radio no longer has us, or "" if it does."""
        return ""

    def back_off(self):
        """Seconds to leave Bluetooth alone: none the first time, then longer each time it drops again soon."""
        now = time.monotonic()
        if now - self.fell > 180:                   # it had been holding: that run is forgotten
            self.drops = 0
        self.drops, self.fell = self.drops + 1, now
        wait = 0 if self.drops == 1 else min(120, 15 * 2 ** (self.drops - 2))
        self.resume = now + wait
        return wait

    async def why_dropped(self):
        """What the system says about a Bluetooth failure, for DEBUG MODE."""
        return ""

    def due_again(self, device):
        return time.monotonic() - self.tried.get(device, -1e9) >= AGAIN_AFTER

    async def met(self, device, meet):
        """Meet them, and remember when to bother them again: soon, after a failed attempt."""
        await asyncio.sleep(random.uniform(0, min(2, TICK)))  # avoid meeting head-on
        self.stage = "connect"
        done = await meet()
        self.tried[device] = time.monotonic() - (0 if done else max(0, AGAIN_AFTER - 60))

    async def run(self):
        self.export()
        said = None
        while True:
            try:
                await self.step()
                said = None
            except Exception as e:  # Bluetooth off, adapter gone, BlueZ restarted
                why = f"passing paused: {type(e).__name__}: {e}"
                if why != said:     # once is enough: the log must not grow all day
                    self.note(f"PASS = FALSE: {why}")
                    system = debuglog.on() and await self.why_dropped()
                    if system:
                        self.note(f"the system's Bluetooth log:\n{system}", False)
                self.back_off()
                said = why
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


async def asked_to_quit(note, quit_asked):
    note.unlink(missing_ok=True)
    while not note.exists():
        await asyncio.sleep(1)
    note.unlink(missing_ok=True)
    quit_asked.set()


def stopped(task):
    if not task.cancelled() and task.exception():
        e = task.exception()
        debuglog.log("helper", "CRASH\n" + "".join(traceback.format_exception(e)))


async def serve(make, tray_class):
    """make() gives the radio's helper; tray_class draws the icon."""
    helper = None
    try:
        helper = await make()
        quit_asked = asyncio.Event()
        tray = tray_class(helper, quit_asked.set)
        helper.on_visitor = tray.notify
        tasks = [asyncio.ensure_future(helper.run()), asyncio.ensure_future(tray.run()),
                 asyncio.ensure_future(remind(lambda: family.active_folder(data_dir())))]
        if os.name == "nt":                 # no service manager to stop us: we are asked by a note
            tasks.append(asyncio.ensure_future(asked_to_quit(data_dir() / "helper.quit", quit_asked)))
        for task in tasks:
            task.add_done_callback(stopped)
        await quit_asked.wait()             # "Quit" in the tray menu
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    except Exception:
        debuglog.crash("helper")
        raise
    finally:
        if helper:
            await helper.stop()
            helper.status("OFF")


