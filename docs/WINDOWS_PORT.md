# Making Deckpass run on Windows

What had to be done to turn a Linux game into a Windows installer and a portable exe, and what went
wrong on the way. Build both with `windows/build.sh WORK_DIR OUTPUT_DIR`, on Linux.

## What gets built

| File | What it is | Size |
|---|---|---|
| `Deckpass-setup-x64.exe` | Installer (NSIS). Installs for one user, no administrator | about 37 MB |
| `Deckpass-portable-x64.exe` | One file that unpacks beside itself on first run | about 37 MB |

Inside: python.org's "embeddable" Python 3.12, the Windows builds of pygame-ce, cryptography, bleak and
pywinrt, the game, and a small launcher, `Deckpass.exe`.

## What was Linux-only, and what replaced it

| Job | Linux | Windows | Where |
|---|---|---|---|
| Passing: being found | BlueZ over D-Bus | Windows' GATT service provider | `winpassing.py` |
| Passing: finding others | BlueZ | bleak | `winpassing.py` |
| Tray icon and menu | StatusNotifierItem | Win32 `Shell_NotifyIcon`, plain ctypes | `winshell.py`, `wintray.py` |
| Notifications | `org.freedesktop.Notifications` | A balloon from the tray icon | `winshell.py`, `awards.py` |
| Chime | the system's sound player | `winsound` | `awards.py` |
| Background helper | systemd user service | the "Run" registry entry and a detached process | `winstart.py`, `service.py` |
| Stopping the helper | systemd | a `helper.quit` note it watches for | `passcore.py` |
| File locks | `fcntl` | `msvcrt` | `store.py` |
| Saves | `~/.local/share/deckpass` | `%LOCALAPPDATA%\Deckpass`, or `DeckpassData\saves` | `store.py` |
| Which device this is | `/sys/class/dmi` | the BIOS registry key | `hardware.py`, `pads.py` |
| Steam games | folders under home | also the path Steam records in the registry | `games.py` |
| Screenshots | Pictures, Steam | also `Videos\Captures` and OneDrive Pictures | `journal.py`, `me.py` |
| SD card for music | `/run/media` | the first removable drive | `player_screen.py` |
| Restarting itself | `execv` | start a new process | `deckpass.py` |

To avoid two copies of the passing and tray logic drifting apart, the parts both systems share were
moved out of the Linux files into `passcore.py` and `traycore.py`. Cards, what may be shared and the
three steps of a pass are one piece of code, so a Windows player and a Linux player speak the same way.
The rule that calendars and journals are never shared is checked there (`tools/check_sharing.py`).

## Fitting it to handhelds, and keeping it light

- **Display scaling:** Windows handhelds scale their screens by 150% or more. The game declares itself
  DPI aware, so it draws real pixels instead of being stretched and blurred.
- **Compiled ahead:** all Python code is precompiled, so no start waits for it.
- **Stripped:** Python's console programs, database, TLS and installer parts, and pygame's tests, docs,
  examples and headers are left out. The folder is about 69 MB on disk.
- **Writes nothing beside itself** while running.
- Frame rate limits and large-screen handling are the same code as on Linux.

## Problems met on the way

1. **Windows file replacing fails while another program is reading the file.** Saves now retry briefly.
2. **Text files would have used a Windows code page.** The launcher turns on UTF-8 mode.
3. **64-bit handles get cut short in ctypes** unless every Win32 function's types are declared.
4. **Stripping too much:** `python3.dll` looks unused, but cryptography needs it. Without it the game
   stopped at "DLL load failed".
5. **A program opened from Explorer has nowhere to print to.** The launcher points the output at
   nothing, and the background helper keeps a small `passing.log` instead.
6. **A repeating Bluetooth error would have filled that log.** The same error is now written once.
7. **The portable copy must leave no trace:** no "Run" entry, and closing the cafe closes its helper.

Testing tool quirks, not Deckpass faults: Wine crashed with this build machine's environment variables
(run with a clean one), Python under Wine can't start with its output sent to a file (use a pipe), and
NSIS programs need the 32-bit half of Wine.

## Tested, under Wine on Linux

- Installer: installs, makes shortcuts and the uninstall entry, the game runs, uninstalls, keeps saves.
- Portable: unpacks, runs, saves beside itself, adds no "Run" entry, nothing left running after closing.
- The window draws, and these work: saving, locks, calendar, finding Steam games, tray notes, chime,
  tray icon, starting and stopping the background helper.

## Not tested

- **Real Windows, on any device.** Wine is a stand-in.
- **Bluetooth passing on Windows.** Wine has no Bluetooth: the code loads and fails politely, and has
  never passed a card. Windows to Windows and Windows to Linux both need two real devices.
- How the tray icon, notifications and sound look and behave on real Windows.
- ROG Ally, Legion Go and Steam Deck hardware running Windows.

## Known differences from Linux

- No `ADD TO STEAM` button. Add `Deckpass.exe` in Steam by hand ("Add a non-Steam game").
- A docked handheld is not detected, so button names follow the built-in controls until you pick them.
- The files are not code-signed, so SmartScreen may warn.
