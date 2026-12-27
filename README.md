# Deckpass

StreetPass, revived for PC gamers on the Steam Deck.

Pass someone else running Deckpass and you each get the other's profile card. They turn up as a visitor in your own cozy pixel-art cafe, **Cafe Deckadia**.

**Status: early test version. There is no public download yet.** The game is playable and has had a first try on a Steam Deck, but the newest changes have not been checked there yet. Passing has only been tested against a simulated Bluetooth, never between two real devices.

## See it before you download it

Screenshots from the current development build, running in demo mode with Steam Deck controls. The visitors, their devices and the game names are made up.

**The cafe**
![The cafe](docs/screenshots/cafe.png)

**The gate, where newcomers wait to be greeted**
![Visitors waiting at the gate](docs/screenshots/gate.png)

**Say hello: their picture starts blurred**
![Greeting a visitor](docs/screenshots/greet.png)

**The doorman turns blocked people away**
![The doorman](docs/screenshots/doorman.png)

**A visitor's profile card**
![Profile card](docs/screenshots/card.png)

**The guest book**
![Guest book](docs/screenshots/guest-book.png)

**Arrange and decorate it your way**
![Arrange mode](docs/screenshots/arrange.png)

**Your own music or cafe lofi**
![Music player](docs/screenshots/music.png)

**First-time setup**
![Picture, name, status, cafe name, device and OS](docs/screenshots/setup-you.png)
![The built-in keyboard](docs/screenshots/keyboard.png)
![Choosing which games to show](docs/screenshots/setup-games.png)

**Parental controls**
![Parental controls](docs/screenshots/parents.png)

## What's in it

- **Passing over Bluetooth**, even while you play a game. No internet required, and no Wi-Fi passing. A sleeping Deck can't pass.
- **Profile cards:** your own picture and name, a short status, last game played, favorites and what you've played most lately.
- **Show off your rig, lightly:** your card can say what you play on (Steam Deck, ROG Ally, Legion Go, AYN Thor or PC) and your OS. No graphics card, processor or memory details. Each can be hidden, and parents can lock both.
- **A gate for visitors:** newcomers wait outside until you greet them or let everyone in. A doorman of our own turns blocked people away, and they never learn about it.
- **Private by default:** every game starts hidden. You choose what people can see.
- **Safe for families:** strangers start blurred, with blocking and parental controls.
- **Regulars:** pass someone again another day and the cafe tells you they're back.
- **Your cafe:** give it your own name, move furniture on a grid or freely, change chairs, floors, walls and lights, save layouts, and upgrade the counter with virtual coins. No microtransactions, ever.
- **Music:** original lofi tracks, or your own music, played from where it already is.
- **Tray icon (desktop mode):** a light shows whether Bluetooth is on, it can switch Bluetooth on for you if you allow it, and a notification counts the day's visitors.
- **Controllers:** Steam Deck and controller controls on every screen, plus touch, mouse and keyboard.

No mascot, and no Mii's. Want them? Fork it and make your own.

## Good to know

- **Other handhelds:** the game is built to fit ROG Ally and Legion Go screens and controls. For the AYN Thor there is an experimental ARM build for Linux (such as ROCKNIX), not Android. None of these three has been tried on the real device.
- **Trying it alone:** start it with `--demo` to get pretend visitors. The demo keeps its own save, so your real cafe isn't touched.
- **Background service:** passing is on by default, so finishing setup adds a small service under your user. Before deleting the app, turn passing off under **Parent**.
- **Not there yet:** cafe upkeep costs, and non-Steam games in setup.

## Design

See the [design doc](docs/DESIGN.md). Newer mockups and decisions are in the [design pull request](https://github.com/theStyleWithin/Deckpass/pull/1), and the game's code is in the [game pull request](https://github.com/theStyleWithin/Deckpass/pull/2), until they are merged.

## License

[REE Open Source License 2.0](https://github.com/theStyleWithin/REE-Open-Source-License-REE-1.0-). Third-party software used by Deckpass keeps its own license. The pixel letters are from font8x8_basic by Daniel Hepper, which is in the public domain.
