# The Deckpass app

Has: Cafe Deckadia, which you can rename in Setup or by selecting its sign (moving furniture on a grid or freely, mirror, undo, saved layouts, catalogues, paint, virtual coins, counter upgrades, staff), a gate where newcomers wait to be greeted, parents can block a game so it never shows on a card again (and can save a small report about it), a recipe swap (each card carries a weekly ingredient) and a passport of stamps, both in the guest book, a doorman who turns blocked people away, passing over Bluetooth with a background helper, profile cards that can say what you play on, a guest book with regulars, first-time setup with a built-in keyboard, family profiles (each with its own save, a parent or guardian in charge, and play time for children), parental controls with a block list (setup asks whether an adult or a child will play), lofi tracks plus a player for your own music, and controller, touch, mouse and keyboard input.

**Passing has only been tested against a pretend Bluetooth**, never between two real devices. The game has had a first try on a Steam Deck; the newest features have not.

## What your card says about your machine

A device family (Steam Deck, Steam Machine, Steam Frame, ROG Ally, Legion Go, AYN Thor or PC) and the name of your system, such as SteamOS. Nothing else about your hardware is shared. Setup shows exactly what will be sent, with a separate switch for the device and for the system. Parental controls can hide both behind the PIN, and child mode does so automatically.

If you switch it on (`ARRANGE`, then `LAYOUTS`), your card also carries your cafe's furniture and colours, with no names or words. It is off by default and never sent from a child's profile.

## Handhelds

The game fits itself to the screen, and button names follow the device (Steam Deck, or Xbox style on a ROG Ally, Legion Go or AYN Thor; the PAD button changes them). `build_appimage.sh WORK OUT aarch64` builds for ARM Linux, such as ROCKNIX on an AYN Thor. It uses the Thor's top screen only and does not run on Android. If it will not start there, run it with `--appimage-extract-and-run`.

## Trying it alone

Start it with `--demo` (in Steam: add it to the launch options). A **+ DEMO** button brings in pretend visitors. The demo has its own save, so your real cafe is untouched, and it never turns passing on.

## Passing

After setup, Deckpass runs a small service as your user (`deckpass-passing.service`) so it keeps passing while you play. It needs Bluetooth, not the internet. Before deleting the AppImage, turn passing **Off** in Parental Controls, or run `systemctl --user disable --now deckpass-passing`.

## Tray icon

While passing is on, the helper puts a coffee cup in the system tray. The dot on it is a health light (**green** when Bluetooth is on, **red** when it is off) and the cup is gold while passing, grey when not. Its menu has the status, how many visitors are waiting, **Open Deckpass**, **Open in a window**, **Minimize to tray**, **Pause cafe sounds**, **Close the cafe**, **Pause passing**, **Turn Bluetooth on for me** and **Quit until next start**. **Turn Bluetooth on for me** is off unless you tick it; ticked, the helper switches Bluetooth back on whenever it finds it off, in Game Mode too. If your PC only lets an administrator do that, ticking the box brings up the system password prompt once; nothing permanent is changed, and it never prompts on its own. Untick and tick again to be asked again. Opening the cafe ends a pause.

When someone passes, a system notification says **Deckpass received 1 visitor!** and counts up through the day. It names nobody. Game Mode does not show these. Steam's Game Mode has no tray; the helper still runs there.

## Limits

- Setup lists installed Steam games only.
- A sleeping Deck can't pass.
- The parent PIN locks setup. A forgotten one means deleting `~/.local/share/deckpass/profile.json`.
- If something crashes, the reason is written to `~/.local/share/deckpass/error.log`.

The pixel letters are from font8x8_basic by Daniel Hepper, which is in the public domain.

## For developers

Run from source with `pygame-ce`, `dbus-fast` and `cryptography` installed: `python app/deckpass.py --windowed`
Build the AppImage: `app/build_appimage.sh WORK_DIR OUTPUT_DIR` (add `aarch64` for ARM; install `binutils-aarch64-linux-gnu` first to keep that build small)

## HD look and achievements

- `python3 tools/paint_rooms.py` (from the repo root; needs numpy and scipy) repaints the room
  layers in `assets/hd`. The game itself only needs pygame. Without those pictures it uses the classic look.
- `awards.py` holds the achievements and their chime, which is made in code.
- `looks.py` is the figure's choices (carried in the card), `avatar.py` draws them; the maker is in setup.
- `wardrobe.py       buying clothes, looks and picture frames
- `wear.py, frames.py  drawing them
- `roam.py           first person, third person and free camera
- `punch.py          punching in the camera views, and how people take it
  traylink.py       how the cafe and the tray icon talk
  day_screen.py     one day of the calendar: the game played and your plans
  plans.py          plans and their reminders
  clock.py          the system time, and what the sky is doing
  calendar_screen.py the calendar and the switches for seasonal effects
  daylight.py       day and night at the windows, and the sunlight
- `antics.py  lifting people off the floor with the mouse, and dropping them
- `floor.py` is table service: newcomers walk in, the waitress takes the order to the counter and brings it back.
- `furniture.py` draws the newer tables, plants, decorations and counter things.
- `life.py` is what the little people do: moods, chats and errands. All their lines are in it.
- `plugins.py` loads plugins and mods; `plugins/` at the repo root has the guide, the AI prompt and an example.
- `simulate.py` makes the pretend visitors of simulated passing. Its game list is what children read.
- `backup.py` exports and imports profiles. It must never include a child's; see `NAMES` for all a file may hold.
- `steam.py` is ADD TO STEAM: it asks Steam to add the AppImage, and edits none of Steam's files.

`journal.py` and `journal_screen.py` are the game journal. Like the calendar, it is never sent by passing.
