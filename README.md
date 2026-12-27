# Deckpass

StreetPass, revived for PC gamers on the Steam Deck.

Pass someone else running Deckpass and you each get the other's profile card. They turn up as a visitor in your own cozy pixel-art cafe, **Cafe Deckadia**.

**Status: early test version. There is no public download yet.** The game is built and playable, but **nothing has been tried on a real Steam Deck**, and passing has only been tested against a simulated Bluetooth, never between two real devices.

## See it before you download it

Real screenshots from the current development build, running in demo mode. The visitors are pretend and the game names are made up.

**The cafe**
![The cafe](docs/screenshots/cafe.png)

**A visitor's profile card**
![Profile card](docs/screenshots/card.png)

**The guest book**
![Guest book](docs/screenshots/guest-book.png)

**Arrange and decorate it your way**
![Arrange mode](docs/screenshots/arrange.png)

**Your own music or cafe lofi**
![Music player](docs/screenshots/music.png)

**First-time setup**
![Picture, name and status](docs/screenshots/setup-you.png)
![Choosing which games to show](docs/screenshots/setup-games.png)

**Parental controls**
![Parental controls](docs/screenshots/parents.png)

## What's in it

- **Passing over Bluetooth**, even while you play a game. No internet required, and no Wi-Fi passing. A sleeping Deck can't pass.
- **Profile cards:** your own picture and name, a short status, last game played, favorites and what you've played most lately.
- **Private by default:** every game starts hidden. You choose what people can see.
- **Safe for families:** strangers start blurred, with blocking and parental controls.
- **Regulars:** pass someone again another day and the cafe tells you they're back.
- **Your cafe:** move furniture on a grid or freely, change chairs, floors, walls and lights, save layouts, and upgrade the counter with virtual coins. No microtransactions, ever.
- **Music:** original lofi tracks, or your own music, played from where it already is.
- **Controllers:** Steam Deck and controller controls on every screen, plus touch, mouse and keyboard.

No mascot, and no Mii's. Want them? Fork it and make your own.

## Good to know

- **Trying it alone:** start it with `--demo` to get pretend visitors. The demo keeps its own save, so your real cafe isn't touched.
- **Background service:** passing is on by default, so finishing setup adds a small service under your user. Before deleting the app, turn passing off under **Parent**.
- **Not there yet:** cafe upkeep costs, and non-Steam games in setup.

## Design

See the [design doc](docs/DESIGN.md). Newer mockups and decisions are in the [design pull request](https://github.com/theStyleWithin/Deckpass/pull/1), and the game's code is in the [game pull request](https://github.com/theStyleWithin/Deckpass/pull/2), until they are merged.

## License

[REE Open Source License 2.0](https://github.com/theStyleWithin/REE-Open-Source-License-REE-1.0-). Third-party software used by Deckpass keeps its own license.
