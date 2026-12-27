# The cafe app (first playable version)

Has: the cafe, moving furniture (grid, free, mirror, undo, buy and store), virtual coins, profile cards for **test guests**, three lofi tracks with rain, first-time setup with the built-in keyboard, parental controls with a block list, a player for your own music, mouse, touch, keyboard and controller input, and saving.

Not built yet: passing, Parental passing hours are saved but have no effect until passing exists. Setup lists installed Steam games only. The parent PIN locks setup; a forgotten one means deleting `~/.local/share/deckpass/profile.json`.

Test guests exist only to try the screens before passing works. They are removed when passing is built, because the design has no fake visitors.

Run from source with `pygame-ce` installed: `python app/deckpass.py --windowed`
Build the AppImage: `app/build_appimage.sh WORK_DIR OUTPUT_DIR`
