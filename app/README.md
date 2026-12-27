# The cafe app (first playable version)

Has: the cafe, moving furniture (grid, free, mirror, undo, buy and store), virtual coins, profile cards for **test guests**, three lofi tracks with rain, mouse, touch, keyboard and controller input, and saving.

Not built yet: passing, first-time setup, parental controls, your own MP3s, the built-in keyboard, choosing your profile.

Test guests exist only to try the screens before passing works. They are removed when passing is built, because the design has no fake visitors.

Run from source with `pygame-ce` installed: `python app/deckpass.py --windowed`
Build the AppImage: `app/build_appimage.sh WORK_DIR OUTPUT_DIR`
