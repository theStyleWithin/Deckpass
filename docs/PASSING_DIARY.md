# Passing diary

The history of getting two devices to pass each other over Bluetooth: what went wrong, what was changed and what is still unknown. It grows with every build until passing works.

**Where things stand:** passing has **not** yet worked between two real devices. The furthest seen: one device heard another running Deckpass.

Want to add to it? [Send a passing report](../README.md#passing-didnt-work-send-a-report), or [suggest a fix](../README.md#spotted-something-suggest-a-fix).

## Open problems

| # | Problem | State |
|---|---|---|
| 1 | A PC and a Steam Deck have not passed each other | Open |
| 2 | The Deck's Bluetooth service stopped answering | Fix built, not tried on real hardware |
| 3 | Short Bluetooth access popups on a PC | Cause not known |

## Stress test

Anyone can read and run it: [`tools/passing_stress.py`](../tools/passing_stress.py). Two of the game's real passing helpers meet through a **pretend** Bluetooth.

```bash
python3 tools/passing_stress.py 500 7
```

| What it puts them through | Result, 30 December 2026 |
|---|---|
| A clean link | Both cards arrive intact |
| The same person twice in a day | Nothing arrives twice |
| 500 rounds where 3 operations in 100 fail and some data is altered (seed 7) | 879 of 1000 cards got through; no damaged card accepted; neither helper stopped |
| Every piece of the card altered | Nothing accepted |
| One blocks the other | No card moves either way |
| Passing switched off on one side | No card moves |
| The Bluetooth service restarts | Both advertise and pass again |
| The signal keeps dropping | Each retry waits longer, up to two minutes |

**What this does not show:** anything about real Bluetooth hardware. The pretend Bluetooth behaves the way the game expects a real one to, and that expectation may itself be wrong. So this checks the game's logic, not its assumptions about your hardware. That is what your logs are for.

## Virus scanner flags

DEBUG and passing have to stay clean on VirusTotal, or nobody will run them. What set scanners off so far, and what was done. Every file and result is in the [scanning notes](SCANNING.md).

| Flag | What it was on | Cause | What was done | State |
|---|---|---|---|---|
| TrendMicro-HouseCall `Trojan.Linux.Gen` | The AppImage launcher, on its own, unchanged from its download | The launcher project's rolling `continuous` release | Pinned its dated release `20251108`, with a checksum | **Fixed:** 0/64 |
| Microsoft `Trojan:Script/Wacatac.B!ml` | Several whole AppImages | **Not known.** `!ml` is a machine-learning guess | Removed scripts the game never runs; slimmed DEBUG so it reads no system log and runs no other program; added the ten minute auto-off | **Gone in the latest builds** (0/58), but no single change is known to have done it, so it can come back |

The rule: never hide or disguise anything to get past a scanner. Make the program do less, and say what was flagged.

## Builds

Newest first. "Tried" means on real devices, not the pretend Bluetooth used in our tests.

### 30 December 2026: final build for testing

Controller mapping, playtest fixes and safer saving. **No change to how passing works**, so problem 1 is still open. The [stress test](#stress-test) still passes. Scan result: 1/64, Microsoft only, a machine-learning guess that we treat as a false positive ([scan history](SCANNING.md)).

### 30 December 2026: a smaller, safer DEBUG mode

- **Changed:** DEBUG records only what passing needs, lets you leave out the kind of device and the system, runs no other program, reads no system log, and switches itself off after ten minutes.
- **Why:** a build was flagged by virus scanners ([scanning notes](SCANNING.md)), and a log should hold no more than it has to.
- **Tried:** no passing report from this build yet.

### 29 December 2026: the Deck's Bluetooth recovery

- **Seen:** a Steam Deck log (build `v0.1.0-58-g3e9a5ca`) showed the Deck's Bluetooth service stopped answering (`NoReply`) soon after Deckpass put its signal back. An older build's log had no such error.
- **Suspected:** registering the signal again while the scan was still running. Not proven.
- **Changed:** recovery now stops the scan before starting over, waits longer after each failure, and DEBUG records why the signal dropped.
- **Tried:** not yet.

### 29 December 2026: first sighting

- **Seen:** a PC log (build `v0.1.0-58-g3e9a5ca`): after 8 minutes it had heard **1 device running Deckpass**. The latest scan showed none, and the log was too short to show whether a meeting was tried.

### 29 December 2026: stop tearing everything down

- **Seen:** a Steam Deck log showed everything being removed and registered again every few seconds.
- **Changed:** only the signal is put back when Bluetooth drops it, and the reason is logged. DEBUG also counts devices heard and signal drops.

### 28 December 2026: DEBUG mode

- **Seen:** a PC and a Steam Deck did not pass each other, with nothing recorded to say why.
- **Changed:** added DEBUG, a small log on each device of what passing does.

### 28 December 2026: Windows

- **Changed:** Windows got its own Bluetooth code.
- **Tried:** only under Wine, never on real Windows. Passing on Windows is untested.

### 27 December 2026: first version

- **Changed:** a throwaway [Bluetooth test](BLUETOOTH_TEST.md), then passing built into the game: each device advertises itself over Bluetooth LE, looks for others and swaps cards.
- **Tried:** only against a pretend Bluetooth.

## Adding an entry

Each new build or report gets one, at the top of **Builds**: the date and build, what was **seen**, what was **suspected**, what was **changed**, and whether it was **tried**. Keep a guess marked as a guess until a log proves it. Leave out names, Bluetooth addresses and anything personal.

## 31 December 2026: DEBUG mode moves out of the game

At the project author's decision, the recording is now its own program, **Deckpass Maintenance**, and the game keeps
none of it. The game has one small hook that tells the tool what passing is doing while the tool runs. The tool now reads Bluetooth's own list for
the radio report, and the game counts and reports nothing for research. On Windows the once-a-minute scan line is
gone, and the tool is for Linux only. Checked in code:
a meeting between two helpers reaches the record, with no names in it. Not tried: a Steam Deck, real Bluetooth, or
running both in Game Mode. Why: see the side experiment in [SCANNING.md](SCANNING.md).
