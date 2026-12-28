"""Which Deckpass this is, going by the releases on GitHub. Nothing is looked up online.

A release build says its tag, such as v0.1.0. A newer build says how far past it is, such as
v0.1.0-28-g1a2b3c4: 28 changes after that release, at commit 1a2b3c4. The build scripts write that into
the RELEASE file beside this one; run from the source, git is asked.
"""
import subprocess
from pathlib import Path

LAST = "v0.1.0"                 # the newest release, if neither of the above can say


def version():
    here = Path(__file__).resolve().parent
    try:
        return (here / "RELEASE").read_text().strip()[:40] or LAST
    except OSError:
        pass
    try:
        if (here.parent / ".git").exists():
            ran = subprocess.run(["git", "-C", str(here.parent), "describe", "--tags"],
                                 capture_output=True, text=True, timeout=5)
            if ran.returncode == 0:
                return ran.stdout.strip()[:40]
    except (OSError, subprocess.SubprocessError):
        pass
    return LAST
