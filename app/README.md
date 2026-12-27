# The Deckpass app

Has: Cafe Deckadia (moving furniture on a grid or freely, mirror, undo, saved layouts, catalogues, paint, virtual coins, counter upgrades, staff), passing over Bluetooth with a background helper, profile cards, a guest book with regulars, first-time setup with a built-in keyboard, parental controls with a block list, lofi tracks plus a player for your own music, and controller, touch, mouse and keyboard input.

**Passing has only been tested against a pretend Bluetooth**, never between two real devices. Nothing has been run on a Steam Deck.

## Trying it alone

Start it with `--demo` (in Steam: add it to the launch options). A **+ DEMO** button brings in pretend visitors. The demo has its own save, so your real cafe is untouched, and it never turns passing on.

## Passing

After setup, Deckpass runs a small service as your user (`deckpass-passing.service`) so it keeps passing while you play. It needs Bluetooth, not the internet. Before deleting the AppImage, turn passing **Off** in Parental Controls, or run `systemctl --user disable --now deckpass-passing`.

## Limits

- Setup lists installed Steam games only.
- "Upkeep" costs from the design are not built.
- A sleeping Deck can't pass.
- The parent PIN locks setup. A forgotten one means deleting `~/.local/share/deckpass/profile.json`.
- If something crashes, the reason is written to `~/.local/share/deckpass/error.log`.

## For developers

Run from source with `pygame-ce`, `dbus-fast` and `cryptography` installed: `python app/deckpass.py --windowed`
Build the AppImage: `app/build_appimage.sh WORK_DIR OUTPUT_DIR`
