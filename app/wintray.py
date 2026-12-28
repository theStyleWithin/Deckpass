"""The tray icon on Windows: the same menu as on Linux, drawn by Windows."""
import asyncio

import traylink
import winshell
from traycore import BLUETOOTH, LIGHT, SOUND, Core, icon


class Tray(Core):
    def __init__(self, helper, on_quit):
        super().__init__(helper, on_quit)
        self.icon, self.loop = None, None

    def pixels(self):
        wide, high, data = icon(self.shown[0] == "Passing: on", self.shown[4])[0]
        return wide, high, data

    def tip(self):
        light = "Bluetooth: " + ("on" if self.shown[4] else "off")
        return " · ".join(("Deckpass", light, *self.shown[:2]))

    def menu(self):
        """[(number, label, enabled, checked)]. The light is words only: menus have no color dots."""
        out = []
        for number, (label, enabled) in self.entries().items():
            if number == LIGHT:
                label = label.split(" ", 1)[1]
            checked = (number == BLUETOOTH and self.shown[3]) or (number == SOUND and self.shown[5])
            out.append((number, label, enabled, bool(checked)))
        return out

    def refresh(self):
        now = self.read()
        if now == self.shown:
            return False
        self.shown = now
        if self.icon:
            self.icon.update(self.pixels(), self.tip())
        return True

    def later(self, act, *args):
        """From the icon's thread to the passing's, where it belongs."""
        self.loop.call_soon_threadsafe(act, *args)

    def notify(self, count):
        self.should_chime()
        if self.icon:
            self.icon.balloon("Deckpass", self.arrived(count))

    async def run(self, interval=2):
        self.loop = asyncio.get_running_loop()
        try:
            self.icon = winshell.Icon(self.pixels(), self.tip(), self.menu,
                                      picked=lambda n: self.later(self.clicked, n),
                                      clicked=lambda: self.later(self.open_cafe))
            while True:
                try:
                    if self.icon.added:
                        traylink.tray_says(self.folder)     # the cafe only hides while this is true
                    self.refresh()
                except Exception as e:  # the icon must never stop the passing
                    print(f"tray: {type(e).__name__}: {e}", flush=True)
                await asyncio.sleep(interval)
        finally:
            if self.icon:
                self.icon.close()
