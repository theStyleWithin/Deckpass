# Passing diary

The history of getting two devices to pass each other over Bluetooth: what went wrong, what was changed and what is still unknown. It grows with every build until passing works.

**Where things stand:** passing has **not** yet worked between two real devices. The furthest seen: one device heard another running Deckpass.

Want to add to it? [Send a passing report](../README.md#passing-didnt-work-send-a-report).

## Open problems

| # | Problem | State |
|---|---|---|
| 1 | A PC and a Steam Deck have not passed each other | Open |
| 2 | The Deck's Bluetooth service stopped answering | Fix built, not tried on real hardware |
| 3 | Short Bluetooth access popups on a PC | Cause not known |

## Builds

Newest first. "Tried" means on real devices, not the pretend Bluetooth used in our tests.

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
