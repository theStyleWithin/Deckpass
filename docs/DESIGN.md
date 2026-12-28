# Deckpass design

First draft, 27 December 2026. **Nothing is built or tested yet.**

Marks used below: items with no mark are decided. **(proposed)** is a suggestion not yet agreed to. **(untested)** depends on a check on a real Steam Deck.

## What it is

StreetPass revived for PC gamers, running on the Steam Deck. When you pass someone else running Deckpass, you each get the other's profile card, and they turn up as a visitor in your cafe, **Cafe Deckadia**.

Deckpass is its own app, with original art and sounds. It has no mascot. It does not connect to any other app's service or users.

## Passing

- Passes go over Bluetooth. (The Steam Deck has no NFC hardware.)
- It keeps passing in the background while you play a game. **(untested)**
- A sleeping Deck is not expected to pass anyone. **(untested)**
- No Wi-Fi passing, and no internet connection is required. The app only goes online if that benefits the app.
- It is not a tool for setting up online games or parties.
- It works without root, and setup is easy enough for anyone. **(untested)**
- A blocked person is not passed: no card goes either way. **(proposed)** A blurred person's card still arrives and is shown blurred. **(proposed)**
- Every pass is one to one. Nobody's card is carried on to a third person.
- The same person counts once a day at most.
- You can turn visibility off, which stops passing.

### Regulars

Regulars are real people you have passed more than once. The app counts the encounters and shows a pop-up, such as "You've encountered this gamer before! This is your second time." Regulars can get a favorite seat in the cafe. There are no built-in fake visitors.

## Profile card

- A picture of your own as your avatar, and a name
- Last game played
- Favorite games
- The three games you have played most lately
- A very short status

You can blur a person's picture and name without blocking them. You can also block them.

This card look is approved, to be refined later. It shows two states: games shared, and a new stranger sharing nothing.

![Profile card mockup](profile-card-mockup.png)

Game icons sent by a stranger stay blurred until you reveal them. **(proposed)**

## First-time setup

This flow is approved. Each step is its own screen in the app.

1. Picture, name and status
2. What to share; every game starts private
3. Child mode or a parent PIN, both optional
4. Passing on or off, then open the cafe

![First-time setup mockup](setup-mockup.png)

Typing uses a keyboard built into the app, and it must not conflict with the Steam Deck's keyboard. **(untested)**

**(proposed)** The app never opens Steam's keyboard by itself and leaves Steam + X to it. If text arrives from Steam's keyboard or a plugged-in keyboard, the built-in one steps aside and the text goes into the same box.

This keyboard is approved. The app needs lowercase letters too, switched with Shift. **(proposed)**

![Keyboard mockup](keyboard-mockup.png) The app must not say passing works while you play until that is proven on a real Deck. **(proposed)**

## Controls

Deckpass has full Steam Deck and controller support. It detects the type of controller and adjusts itself to that controller's input and use. **(untested)**

- On a Steam Deck, it detects the Deck's own controls as a Steam Deck controller
- The exception: when the Deck is docked and another controller is connected, it uses that controller

How **(proposed)**:

- Recognize Steam Deck, Xbox, PlayStation and Nintendo controllers, with a generic fallback
- Show that controller's own button names and pictures on every screen, and use its usual confirm and back buttons
- Switch as soon as another controller, touch, mouse or keyboard is used, including controllers plugged in while the app is open
- Use the Deck's touchscreen and trackpads; stick dead zones and pointer speed suit each controller
- A setting to pick the controller type by hand, and to remap buttons. Steam Input can present a controller as a different type, so automatic detection will not always be right
- Every screen can be used with a controller alone, and with touch alone

## Privacy

- **Every game is private by default**, including newly installed ones. You choose what to share.
- A card with no shared game only shows that the person is playing something: "It's none of your business, move along."
- A hidden game never leaves your Deck.
- When you go to share a violent or adult game, the app recommends keeping it hidden. It may not recognize every such game, especially non-Steam ones. **(untested)**
- Strangers' pictures and names start blurred. Tap to reveal.

## Parental controls

Very good parental controls are a requirement. These are approved:

![Parental controls mockup](parental-controls-mockup.png)

The passing hours and block count shown are examples. Child mode leaves the hours for the parent to choose. **(proposed)**

- A parent PIN that locks these settings
- A one-tap child mode with the strictest settings
- Keep strangers blurred, with reveal turned off
- Hide status messages and names
- Lock game sharing, so hidden games stay hidden
- Approve a person before their card can be opened
- Block people and review the block list
- Turn passing off, or allow it only at set hours

A PIN cannot be tamper-proof: someone comfortable with desktop mode could delete the app's data.

## Cafe Deckadia

A warm, cozy room in **pixel art**, with rain on the window and lofi music, played a little like a sim.

- People you have passed sit at tables, shown with their pictures and a small handheld. Click the handheld to open their card.
- The cafe fills up as you pass people.
- Drag tables and chairs to rearrange the room, by touch or with the controls.
- The cafe sells virtual coffee and baked goods to visitors by itself.
- Sales earn virtual coins for new decorations and for upkeep and upgrades of the cafe's look.
- **All money is virtual. There are no microtransactions.**
- Staff: you may give visitors jobs, or have the app assign computer-controlled employees. **(proposed: computer staff by default)**
- The handhelds are our own design, not a copy of a real device. **(proposed)**

### Music

Several lofi tracks play in the cafe, and you can choose between them. Three original tracks are approved and in [assets/music](../assets/music): Rainy Window, Morning Pour and Last Table.

**(proposed)** Shuffle or repeat one track; separate volume for music and rain; new tracks bought with cafe coins, with a few free from the start. All tracks are original or licensed for this use, and come with the app, so no internet is needed.

#### Your own music

A built-in music player, for anyone who would rather not hear lofi.

- Plays your own MP3 files
- Keeps a library of your songs
- **Never copies your files into its own folder.** It only remembers where they are.

This screen is approved:

![Music player mockup](music-player-mockup.png)

The songs and folders shown are made up. Removing a song from the library leaves the file in place.

**(proposed)** Add single songs or whole folders, including from the SD card; playlists, shuffle and repeat; also OGG, FLAC and WAV. The app never changes or deletes your files. A moved or missing song is marked, with a way to point to it again. Your library is never shared with people you pass.

### Customization

The cafe is big and built for people who love customizing. Arranging it should be a main part of the app.

Furniture can be placed on a grid or freely.

The cafe is **one room**, not split into sections: big, but not big for its own sake, and not so small that it limits decorating. The starting layout has 8 tables and 16 seats on one screen, four tables each side of the aisle (changed from 12 and 24 to feel less crowded), with a narrow margin at each side for coins and buttons. The mockup below shows the earlier size:

![Cafe Deckadia mockup](cafe-mockup.png)

The names, pictures and numbers in the mockup are made up.

Arrange mode is approved: categories on the left, items on the right, and grid, free placement, mirror, undo, color and saved layouts along the bottom. The cafe stays in full view.

![Arrange mode mockup](arrange-mockup.png)

The items and prices shown are made up.

Ideas **(proposed)**: a guest book listing everyone; visitors taking turns when seats run out; a bigger room or patio; window weather; a jukebox; nothing gets worse while you are away.

## Safety limits for received cards

There is no server, so the app cannot promise that every card comes from a real person or an unmodified app. **(proposed)**

- Treat everything received as untrusted: strict size limits, no links, pictures re-encoded before they are shown
- Strip location and other hidden data from your own picture before it is shared
- Sign cards, so a repeat visitor can be recognized
- Note the trade-off: recognizing a repeat visitor needs a lasting ID, which someone with the right tools could use to notice the same Deck again

## Later

- A daily gift for opening the app: built as coins once a day, more on holidays. **(proposed: the amounts)**
- Upkeep: built as an optional polish that wears nothing out if skipped. **(proposed)**
- The calendar is never shared: see [SHARING.md](SHARING.md).

## Open questions

1. Upkeep: optional touch-ups, or running costs that wear the cafe down if unpaid?
2. Who is it for: friends, or anyone to download?
3. Do puzzles, hats or other games from the first idea list still belong?
4. Is "the three games you have played most lately" the right meaning for the card?

## To check first on a real Deck

1. Can a background helper advertise and scan over Bluetooth while a game runs, without root?
2. Can two Decks transfer a card with a picture in the short time they are in range?
3. What happens to passing when the Deck sleeps and wakes?
