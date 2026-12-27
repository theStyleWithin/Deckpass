"""The optional note a parent can save when a game got through and they blocked it.

It holds the game's name, the dates and two safety settings. Nothing about you,
your child or the visitor goes in, and nothing is ever sent: a parent attaches
the file to an issue if they want to.
"""
import time
from pathlib import Path

BUILD = "2026-12-27"
KEEP = 50               # reports on disk; the oldest go first, so they never pile up


def lines(me, game):
    def on(flag):
        return "on" if flag else "off"

    return ["DECKPASS GAME REPORT", "game: " + "".join(c for c in game if c.isprintable()),
            "date: " + time.strftime("%Y-%m-%d"), "build: " + BUILD,
            "child mode: " + on(me.data["child"]), "strangers blurred: " + on(me.rule("blurred"))]


def save(folder, text):
    """Write one report and return where it went."""
    folder = Path(folder) / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    stamp, n = time.strftime("%Y%m%d-%H%M%S"), 1
    while (path := folder / f"report-{stamp}-{n}.txt").exists():
        n += 1
    path.write_text("\n".join(text) + "\n")
    for old in sorted(folder.glob("report-*.txt"), key=lambda p: p.stat().st_mtime_ns)[:-KEEP]:
        old.unlink(missing_ok=True)
    return path
