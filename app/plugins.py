"""Plugins and mods: Python files a player drops in a folder and switches on.

Both work the same way. A plugin adds something; a mod changes how the game plays. Each
has its own folder, list and button.

The guide for writing them is plugins/README.md in the repository.

A plugin is ordinary code with the same access to the device as the game, so none runs
until the player switches it on, and none runs in a child's profile (the game restarts
first if one had already run). The background
passing helper never loads them.
"""
import importlib.util
import sys
import traceback

from store import read_json, write_json

API = 1
HOOKS = ("start", "tick", "draw", "visitor", "award")


class Api:
    """What a plugin is handed. Everything here stays the same within one API number."""
    version = API

    def __init__(self, app, name, kind="plugins"):
        self.kind = kind
        self.app, self.name = app, name         # app is the whole game: it can change in any release

    def say(self, message):
        """Show a line along the bottom of the cafe."""
        self.app.news.append(str(message).upper()[:60])
        del self.app.news[:-4]

    @property
    def cafe_name(self):
        return self.app.me.cafe_name()

    @property
    def coins(self):
        return self.app.data["coins"]

    def add_coins(self, amount):
        self.app.data["coins"] = max(0, self.app.data["coins"] + int(amount))
        self.app.save()

    @property
    def folder(self):
        """A folder that is this plugin's own, for whatever it wants to keep."""
        path = self.app.root / f"{self.kind}-data" / self.name
        path.mkdir(parents=True, exist_ok=True)
        return path


class Plugins:
    def __init__(self, app, kind="plugins"):
        self.app, self.kind = app, kind         # "plugins" or "mods"
        self.folder, self.switches = app.root / kind, app.root / f"{kind}.json"
        self.loaded, self.broken = {}, {}       # name -> (module, api), name -> what went wrong
        self.ran = False                        # has any plugin code run since the game started
        on = read_json(self.switches, {}).get("on", [])
        self.on = {n for n in on if isinstance(n, str)} if isinstance(on, list) else set()

    def found(self):
        """{name: file} for every plugin in the folder: name.py, or name/__init__.py."""
        found = {}
        try:
            for path in sorted(self.folder.iterdir()):
                if path.name.startswith((".", "_")):
                    continue
                if path.suffix == ".py" and path.is_file():
                    found[path.stem] = path
                elif (path / "__init__.py").is_file():
                    found[path.name] = path / "__init__.py"
        except OSError:
            pass
        return found

    def allowed(self):
        me = self.app.me.data
        return me["done"] and me.get("role") != "child" and not me.get("child")

    def switch(self, name):
        self.on ^= {name}
        self.broken.pop(name, None)
        try:
            write_json(self.switches, {"on": sorted(self.on)})
        except OSError as e:
            print(f"plugins: {e}", file=sys.stderr)
        self.sync()

    def sync(self):
        """Load whatever is switched on and not loaded yet."""
        if not self.on or not self.allowed():
            return
        for name, path in self.found().items():
            if name in self.on and name not in self.loaded and name not in self.broken:
                self.load(name, path)

    def load(self, name, path):
        label = f"deckpass_{self.kind}_{name}"
        self.ran = True
        try:
            spec = importlib.util.spec_from_file_location(
                label, path, submodule_search_locations=[str(path.parent)] if path.name == "__init__.py" else None)
            module = importlib.util.module_from_spec(spec)
            sys.modules[label] = module
            spec.loader.exec_module(module)
        except (Exception, SystemExit):
            return self.stop(name)
        self.loaded[name] = module, Api(self.app, name, self.kind)
        self.call(name, "start")

    def stop(self, name):
        """A plugin that fails is set aside until next time. The cafe carries on."""
        self.loaded.pop(name, None)
        self.broken[name] = traceback.format_exc()
        print(f"plugin {name}:\n{self.broken[name]}", file=sys.stderr)
        self.app.news.append(f"{self.kind[:-1].upper()} STOPPED: {name.upper()[:24]}")

    def call(self, name, hook, *args):
        module, api = self.loaded[name]
        function = getattr(module, hook, None)
        if not callable(function):
            return
        try:
            function(api, *args)
        except (Exception, SystemExit):
            self.stop(name)

    def emit(self, hook, *args):
        if not self.loaded or not self.allowed():
            return
        for name in list(self.loaded):
            if name in self.on:
                self.call(name, hook, *args)
