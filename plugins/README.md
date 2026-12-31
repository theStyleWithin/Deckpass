# Deckpass plugins and mods

This is an early, open slot: there are no official plugins yet. Bring your own ideas.

**No permission needed. Don't ask, don't tell, don't brag, I really don't mind, just build.**
The [license](../LICENSE.md) says the legal version: copy, change and share it, AI tools included.
Keep the licence notice with the code if you pass it on.

## Love Deckpass, but not the cafe?

Make it a different game. Fork it, keep the passing, and replace the cafe with whatever you like:
a dungeon, a garden, a card battler, a space station. **You're allowed to do that with your own
fork.**

**Please change your version's name**, to keep it separate and clearly your own game:
`Deckpass [your name here]` or `[your name here] Deckpass`, for example `Deckpass Dungeons` or
`Garden Deckpass`. Use it in the game's title, your README and your download files. You have
permission from theStyleWithin to use `Deckpass` that way, on top of the license, whose section 7
would otherwise keep names back. Just don't pass your fork off as the official one or as endorsed
by me.

[AI_PROMPT.md](AI_PROMPT.md) has a second prompt made for this.

## Build one with an AI agent

1. Fork this repository and open your fork in an AI development agent.
2. Give it [AI_PROMPT.md](AI_PROMPT.md), with your idea written in the last line.

## Plugin or mod?

- A **plugin** adds something. A **mod** changes how the game plays. Both are files you drop in,
  written the same way, each with its own folder and button (`PLUGINS`, `MODS`). A mod reaches
  into the game through `api.app`, so it may need updating when the game changes.
- You can also change the game's own code in your fork. Anything goes.

## Installing a plugin

1. Put `yourfile.py` (or a folder with an `__init__.py`) in `~/.local/share/deckpass/plugins/`,
   or `~/.local/share/deckpass/mods/` for a mod.
2. In the game, select `PLUGINS` or `MODS` and switch it on.

With `--demo`, the folders are under `~/.local/share/deckpass/demo/`.

**A plugin can do anything on your device that you can. Only add ones you trust or have read.**
None runs until you switch it on, and the background passing helper never loads them.

**Children's profiles reject plugins and mods.** There is no button and nothing runs. If a plugin had run
before you switched to a child, the game restarts first. A fork with changed code is different:
the game cannot reject its own code, so check such a build before a child plays it.

## What a plugin can use (API 1)

```python
NAME = "My plugin"                  # optional, shown in the game
ABOUT = "ONE SHORT LINE"            # optional

def start(api): ...                 # once, when it is switched on
def tick(api): ...                  # every frame, about 30 a second: keep it quick
def draw(api, surface): ...         # over the cafe screen; surface is 640x400, pygame-ce
def visitor(api, who): ...          # who = {"name": str or None, "visits": int, "device": str}
def award(api, key, title): ...     # an achievement was unlocked
```

`api` has `say(text)`, `cafe_name`, `coins`, `add_coins(n)`, `folder` (your own place to save
things) and `version`. `api.app` is the whole game: powerful, and it may change in any release.

`who["name"]` is `None` when the cafe is not showing that person's name. Leave it that way:
they chose to be hidden, or you chose to hide them.

## Check it without a device

From the repository root, with `pygame-ce` installed:

```bash
python3 tools/check_plugin.py plugins/hello.py
```

It runs the plugin in a throwaway demo cafe, sends it visitors and reports any error.
