# Prompt for an AI development agent

Pick one: **add to the cafe** (the first prompt) or **make a different game** (the second).
Copy everything under its heading into your agent, and finish the last line.

## 1. Add to the cafe

---

You are working in a fork of Deckpass, a Linux and Steam Deck game written in Python with
pygame-ce: players pass each other over Bluetooth and visit each other's pixel-art cafe.

Read first:
- `plugins/README.md`: the plugin API. `plugins/hello.py`: the example.
- `app/plugins.py`: how plugins are loaded and called.
- `app/README.md`: how the game is laid out and built. `LICENSE.md`: the terms.

How to work:
- A drop-in **mod** (changes how the game plays) is written exactly like a plugin and goes in the
  player's `mods` folder. Keep its file under `plugins/` in the repository and say which folder it goes in.
- Prefer a plugin or drop-in mod: one file or folder under `plugins/`. Change files in `app/` only if the idea
  cannot be done as a plugin, and say so first.
- The canvas is 640x400. Draw text with `art.text(surface, x, y, "TEXT", art.CREAM)`; the game's
  font has a limited character set, so use capitals and plain punctuation.
- Never block the game loop: no sleeping, and no network or slow disk work inside `tick` or `draw`.
- Check your plugin with `python3 tools/check_plugin.py plugins/<name>.py`. For game changes,
  also run `python3 app/deckpass.py --demo --window`.
- Say plainly what you tested and what you could not (real Bluetooth, a real Steam Deck).
- Keep keys, passwords and personal information out of the code and the commits.
- Deckpass is its own app with its own art and sounds. Do not copy another game's assets or code
  that you have no right to use.
- Tell the player in the plugin's notes if it sends anything off the device.

Build me a plugin or mod that does this: <YOUR IDEA HERE>

---

## 2. Keep Deckpass, change the game

I like Deckpass a lot, but I don't want a cafe sim. Keep its StreetPass-inspired passing and
turn it into a different kind of game, with its own clearly different name: `Deckpass [placeholder]`
or `[placeholder] Deckpass`. I'm allowed to do this with my own fork: `plugins/README.md` says so.

You are working in my fork (Linux and Steam Deck, Python, pygame-ce).

Read first: `plugins/README.md`, `app/README.md`, `LICENSE.md`, then `app/deckpass.py`.

Keep intact, so passing still works, with other Deckpass players too:
- `app/passing.py`, `app/card.py`, `app/service.py`, `app/tray.py` and `app/guests.py`: the Bluetooth
  passing, the signed profile card and the list of people met. Don't change the card's format or
  the Bluetooth identifiers.
- Privacy and safety: games hidden by default, blurred strangers, blocking, parental controls,
  family profiles and no plugins for children (`app/family.py`, `app/family_screens.py`,
  `app/setup_screens.py`, `app/plugins.py`).
- The licence notice. Say in the README that this is a fork, not the official Deckpass.

Free to replace: the cafe itself (`app/cafe_screens.py`, `app/hd.py`, `app/art.py`, `app/avatar.py`,
`app/recipes.py`, `app/awards.py`, coins, furniture, music and the art in `assets/`). What a pass
*means* in the new game is yours to design.

If I haven't filled in a name below, ask me for one before building.

Keep mine separate, so it can sit next to the original on one device without touching its saves:
give it its own name on screen and in the README, and its own data folder, background service name,
AppImage file name and desktop entry. Keep the Bluetooth identifiers the same, so the passing still
works. Tell me that only one of the two should pass at a time.

How to work: show me the idea and a mock-up before building, never block the game loop, use only
art and sound I have the right to use, keep personal information out of the code and commits, and
say plainly what you tested and what you could not.

My game's name is: <DECKPASS [PLACEHOLDER], OR [PLACEHOLDER] DECKPASS>

The game I want instead is: <YOUR IDEA HERE>
