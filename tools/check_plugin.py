#!/usr/bin/env python3
"""Run a plugin in a throwaway demo cafe, with no window, and report what goes wrong.

    python3 tools/check_plugin.py plugins/hello.py
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", DECKPASS_NO_SERVICE="1")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source = Path(sys.argv[1]).resolve()
    if not source.exists():
        sys.exit(f"no such plugin: {source}")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
    with tempfile.TemporaryDirectory() as temp:
        import deckpass

        app = deckpass.App(Path(temp) / "deckpass", demo=True, windowed=True)
        app.screens, app.chosen = None, True
        app.me.data.update(done=True, name="Tester")
        folder = app.plugins.folder
        folder.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if source.is_dir() else shutil.copy)(source, folder / source.name)
        app.plugins.switch(source.stem)
        for n in range(300):
            if n % 60 == 0:
                app.add_demo_visitor()
                app.let_all_in()
            app.update(1 / 30)
            app.draw()
        app.check_awards()
        problem = app.plugins.broken.get(source.stem)
        if problem or source.stem not in app.plugins.loaded:
            sys.exit(f"FAILED\n{problem or 'it was not found: use name.py, or a folder with __init__.py'}")
        print("OK: loaded and ran 300 frames with visitors. It was not tried on a real device.")


if __name__ == "__main__":
    main()
