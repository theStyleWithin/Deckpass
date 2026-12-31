# Deckpass

A cozy pixel cafe to unwind in. Sit on the patio over the valley, make pottery, play chess with the waitress, pat the cat, or just leave it running. It is also your gaming hub: plan play sessions, keep a game journal, and pass other players nearby. It began as StreetPass, revived for PC gamers, and grew into a place with no end and no rush.

![The cafe](docs/screens/main.png)

| On the patio | At the wheel |
| --- | --- |
| ![The patio](docs/screens/porch.png) | ![Shaping a jug](docs/screens/pottery-wheel.png) |

Pass someone else running Deckpass and you each get the other's profile card. They turn up as a visitor in your own cozy pixel-art cafe, **Cafe Deckadia**.

**Status: early test version.** The Linux game has been tried on a PC and a Steam Deck, but the newest fixes have not all been checked on a Deck yet. **Passing has not yet worked between two real devices**; that is what is being worked on. **Deckpass Maintenance**, the tool for researching it, is **coming soon**: it is undergoing crucial critical maintenance. The Windows files have only been run under Wine, and the ARM files only under emulation. The history so far is in the [passing diary](docs/PASSING_DIARY.md).

> [!WARNING]
> **Download and use at your own risk.** Deckpass is an early test version made by one person. It can have bugs, and it comes with no warranty. It talks to strangers' devices over Bluetooth, and that has not yet been tried between two real devices. The parental controls lower the risks but cannot promise your child's safety. See the [license](LICENSE.md).
>
> **See for yourself:** [the passing diary](docs/PASSING_DIARY.md) (what has gone wrong and what was fixed) and the [VirusTotal history](docs/SCANNING.md) (every scan result, flags included). What testing found is in the [testing reports](docs/TESTING_REPORTS.md).

## New in 0.2.0

**[Get 0.2.0 from the release page](https://github.com/theStyleWithin/Deckpass/releases/tag/v02.0)**

**Added since the last round of notes**
- **You pick up where you left off.** Walk in again and you are in the same room and spot, even after closing the game. The game still opens on the main screen.
- **A pot in your hands stays there**, from room to room and after closing, until you set it down, put it away or throw it.
- **The patio door moved** to between the two front windows.
- **TAKE POT in every view**, first person and free camera too.
- **No accidents at the wheel:** a held pot cannot be thrown by the pottery wheel or its shelf, and clicking the left stick no longer undoes.
- **Steam Deck:** only one pointer on screen, the trackpad comes back after sleep, and more PlayStation pads get their own button names.
- **Deckpass Maintenance** is now its own program, coming soon. The game itself keeps no research log.

**Fixed**
- A full or read-only disk no longer crashes the game, and failed saves leave no stray files.
- A trackpad press could stay stuck down.
- The small **PATIO** sign over the door could read as something else.
- Wrong pottery button hints and button map entries, a wrong shelf hint, crowded lines, and pots set down on top of each other.

**Known issues**
- Passing has not yet worked between two real devices.
- With **ROUGH PLAY** on, away from the wheel, D-pad left, left, **A** throws a held pot with no warning. Turn rough play off to rule it out.
- Where **X** takes a pot, the hint at the bottom can still say PUNCH.
- In a crowded cafe, two pots can end up in the same spot.
- The trackpad after sleep has only been tested in simulation.

How it was tested, by whom and for how long is in the [testing reports](docs/TESTING_REPORTS.md). The 0.2.0 Linux game scanned 0/65 on VirusTotal on 31 December 2026; see the [scan history](docs/SCANNING.md).

## Parents: read this first

Deckpass lets your child's device swap a small "profile card" with other players' devices nearby, over Bluetooth. Here is how to make it safer. It takes about five minutes.

### Set it up before your child plays

**First time opening the game?**

1. Type a **nickname**. Never your child's real name.
2. Use a **built-in picture**. Never a photo of your child. Leave the status empty.
3. On the games page, **leave games on `HIDDEN`**.
4. When it asks **who will play**, pick **`A CHILD WILL PLAY`**.
5. Type 4 numbers for your **PIN**. Not a birthday. Don't tell your child.
6. Select `OPEN CAFE`. Done. Child mode is on.

**Already set up?**

1. Select **`SETTINGS`** (top left), then **`SETTINGS`** again, then the **`PARENT`** tab.
2. Turn **`CHILD MODE`** to **`ON`**. It asks for a PIN.
3. Select **`SAVE + LOCK`**. If you skip this, nothing is saved.
4. Select **`SETTINGS`**, then **`PROFILE`**, and check the nickname, picture, status and games, as above.

**Only adults playing?** Pick `I'M AN ADULT`. No PIN is needed and nothing is locked. If you don't need the `PARENT` tab, you can hide it afterwards: `SETTINGS`, `PROFILE`, then `NEXT` to **who will play**, then `PARENT BUTTON`. Parent accounts and child mode always show it.

### A profile for each child

One device can hold a profile for each person, each with its own cafe, visitors and card.

1. In your own setup, pick `I'M AN ADULT`, tick **`I'M A PARENT OR GUARDIAN`** and choose a PIN. Foster carers, godparents and other guardians count too. (Already set up? Select `SETTINGS`, `PROFILE`, then `NEXT` until you reach **who will play**, then select `PARENT OR GUARDIAN`.)
2. Open **`FAMILY`** on the cafe screen and select **`ADD A CHILD`**. Child mode is on for that profile.
3. To let another parent or guardian help, select **`ADD A PARENT`**. They get their own PIN.
4. When the game opens it asks **who's playing**. A child can open their own profile, but needs a parent's PIN to get into anyone else's.

**Play time:** `FAMILY`, then `PLAY TIME`, shows how long your child had Deckpass open. It does not count other games. Your child is told that a grown-up can see it.

**Simulated passing (optional):** want your child's cafe to have visitors without meeting strangers' cards first? Open that account's parental controls (`FAMILY`, then `SETTINGS`, or the `PARENT` tab under `SETTINGS` for your own or a child-mode device) and turn on `SIMULATED PASSING`. Only the cafe's own cast visits (Pip, Otto, Juniper, Marlow, Beatrix and Felix): up to 3 a day drop by while the game is open, and the doorman waves them straight in, with family-friendly game names from a fixed list. They are labelled `SIMULATED`, only the account you switch it on for gets them, and they count for coins, stamps and achievements. It does not turn real passing off: use `PASSING: OFF` if you want only pretend visitors. Turning it off stops new ones at the gate.

**Child settings:** `FAMILY`, then `SETTINGS`. **Removing a child:** `FAMILY`, `PLAY TIME`, then `REMOVE PROFILE` twice. This deletes their cafe too. Adult and parent profiles can't be removed in the game yet.

**Your blocks protect your child too.** Any person or game a parent blocks is blocked in every child's cafe. Unblock it in your own profile and it is unblocked for them. Anything blocked inside a child's cafe stays in that cafe.

**Which card gets swapped:** the profile opened last. After your child plays, open your own profile to pass as yourself again.

### What child mode does

- Other players' pictures and names stay hidden.
- Their status messages and game names are not shown.
- A new visitor waits at the gate until you say OK.
- Your child's card does not say what device they play on, and never includes their cafe.
- Other players' cafes can't be opened.
- No mods or plugins, ever. Cheats stay off unless you turn on `ALLOW CHEATS` in that account's parental controls. They only change that child's own game.

### When someone new is waiting

1. Select `GREET`.
2. Select `OK IT` and type your PIN, then `WELCOME IN`. Or select `BLOCK` to keep them out.

### If you see something you don't like

- **A person:** open their card and select `BLOCK`.
- **A game:** open a card and select `BLOCK GAME`, then pick the game. It disappears from every card. (You only see this button when cards are not blurred, so not in child mode, except on the made-up simulated visitors.)
- After blocking a game you can save a short report. Nothing is sent. If you want to tell me about it, attach the file in [Issues](https://github.com/theStyleWithin/Deckpass/issues). The file is in `~/.local/share/deckpass/reports/` (open it from desktop mode). On Windows it is in `%LOCALAPPDATA%\Deckpass\reports\`.
- **Changed your mind?** Open the `PARENT` tab under `SETTINGS`, then `PEOPLE` or `GAMES`, then `UNBLOCK`, then `SAVE + LOCK`.

### Stop swapping cards

Open the `PARENT` tab under `SETTINGS`, set `PASSING` to `OFF` (or `SET HOURS`), then `SAVE + LOCK`. Passing keeps working in the background while other games are played, so turn it off here if you don't want that.

### Forgot your PIN?

In desktop mode, delete the file `~/.local/share/deckpass/profile.json`. Then open the game, pick the first profile and set it up again with a new PIN (tick **parent or guardian** if you have child profiles). Cafes and visitors stay. That profile's name, settings and block lists are reset. A second parent's profile has its own file, in `~/.local/share/deckpass/profiles/`. On Windows, look in `%LOCALAPPDATA%\Deckpass` instead (the portable copy: `DeckpassData\saves`).

### What this can't do

- The PIN stops young children. An older child who knows desktop mode can delete the game's data and undo your settings.
- No safety system catches everything. Check in now and then, and talk with your child about not sharing personal things.

## Your business is yours

Play time is recorded **on your device only**, for parents to check on their child, and is kept for 30 days. **The developer has no dashboard and cannot see how anyone plays the game.** Nor do I want to know: it's none of my business. Nothing is sent to me. A game report is only shared if you attach it to an issue yourself.


## The pottery corner

A calm corner for unwinding. Press **POTTERY** under MUSIC to go straight to the wheel, or stroll to it on the left front patio.

- **A view while you work.** You throw pots out on the patio, facing the valley. Start from a bowl, vase, jug, mug or plate, add rims, feet and handles, and paint with 24 colours and brushes.
- **Shape, paint, fire.** Hold a mouse button on the clay and move, scroll the wheel, or use the big buttons, stick or arrows. One hand works the side of the pot you point at; **HANDS: ONE / TWO** brings in the other. The wheel keeps the pot round either way. No timer, no score, and the clay cannot be spoiled.
- **On a controller.** Shaping: the D-pad or stick moulds (a light push shapes slowly), **L** and **R** change the height, **LT** smooths, **A** or **RT** goes to painting, **Y** opens the ready shapes and trimmings. Painting: hold **A** and move to paint a line, **L** and **R** change the colour, **Y** the brush, **RT** moves on to firing (only **A** on **FIRE IT** lights the kiln). **X** undoes.
- **Made by hand.** Every push leaves the clay a little uneven, so no two pots match. **SMOOTH** settles it.
- **A cupboard that fills.** Stripe and dots brushes, more colours, wavy and spouted rims, paw feet, a stand and a second handle open as you fire pots. The free and infinite cheats open everything.
- **Keep or sell.** Kept pots sit on your patio shelf, or pick one up and set it on the rail or the deck as decoration. Pots you put in the auction crate sell on the auction day you pick, for pretend coins that go to your wallet. Skip a week and the crate waits. Auction day is an event on the calendar: the cat girl volunteers to call it and the cafe's visitors outbid each other. Picking today's weekday never makes today an auction day: the first one is the following week. Whoever wins a pot grows fond of it: once the auction is over they talk about it, more warmly as the days pass.
- **A breeze.** Now and then a gust stirs the window curtains, then they hang still again.
- **Names and favourites.** Name a pot when it comes out of the kiln or any time from your shelf, and **STAR** the ones you love. Starred pots come to hand first, go on your shared card first, and can be starred in the album too. Names never leave your device.
- **Stickers on pots.** Press **STICKERS** on any kept pot and put your passport's stickers anywhere on it. They stay in your passport too, so use them as often as you like, up to eight a pot.
- **Ratings.** Whoever wins a pot gives it two to five stars. The better they rate your work, the more often they talk about it.
- **Pottery album.** When pots sell at auction, **SAVE** a picture of any you want to remember. They go in the **ALBUM** page of the book, beside the passport, with what each fetched, who took it home and the day.
- **Display shelves.** One shelf a wall in the cafe and two side by side in each kitchen wall. They stay bare until you put a pot there: in third person walk up to one, look up (right stick, R, or drag), press **PLACE POT** and choose a place on its grid.
- **Carry your pots.** **TAKE POT** holds one over your head, in any view. It stays with you from room to room, and after you close the game, until you set it down, put it away or throw it: at a door, X goes through. **SET DOWN** on the floor (where it stays as part of your decor: you walk round it and it shows on the main screen), put it on a shelf, put it away, or **THROW** it. A thrown cup, glass or pot that hits a pot on a shelf or the floor smashes it, and the room reacts. A smashed pot is gone for good.
- **Show them off.** Turn on **ON MY CARD** on the ACTIVITY page to show your newest pots on your profile card (grown-ups only).
- **Smash them, if you dare.** With ROUGH PLAY on, take a pot and choose **THROW**. There is no warning and no undo. By the wheel and its shelf there is no THROW, so nothing breaks while you work, and with ROUGH PLAY off there is none anywhere.

![Shaping on the wheel](docs/screens/pottery-wheel.png)
![Painting](docs/screens/pottery-paint.png)
![The shelf of kept pots](docs/screens/pottery-shelf.png)
![The auction crate](docs/screens/pottery-auction.png)
![The wheel, coffee table and pots on the patio rail](docs/screens/pottery-porch.png)

![Auction day on the calendar](docs/screens/auction-calendar.png)
![The cat girl calls the auction while visitors bid](docs/screens/auction-bidding.png)

| ![Pots on a display shelf](docs/screens/display-shelf.png) | ![The shelf's placing grid](docs/screens/shelf-grid.png) |
|---|---|
| ![Carrying a pot over your head](docs/screens/carry-pot.png) | ![A named, starred pot](docs/screens/pot-name.png) |
| ![The buyer's star rating](docs/screens/auction-rating.png) | ![The pottery album](docs/screens/pottery-album.png) |
| ![Pots on the activity page](docs/screens/activity-pots.png) | ![The solid counter and tables](docs/screens/camera.png) |
| ![Passport stickers on a pot](docs/screens/pot-stickers.png) | ![Placing pots in the kitchen](docs/screens/kitchen.png) |

## See it before you download it

Screenshots from the current development build in its HD look, running in demo mode with Steam Deck controls. The visitors, their devices and the game names are made up.

**Jump to:** [pottery](#the-pottery-corner) · [the patio](#the-patio) · [chess](#chess-on-the-patio) · [controller](#controller) · [maintenance tool](#deckpass-maintenance-for-testers) · [the cafe](#the-cafe) · [visitors](#visitors-and-the-gate) · [around the cafe](#walk-around-sit-and-order) · [seasons and calendar](#day-night-and-seasons) · [game journal](#game-journal) · [make it yours](#make-it-yours) · [setup and family](#setup-and-family)

### The cafe

![A full house](docs/screens/cafe.png)
![The waitress welcomes the boss back](docs/screens/boss.png)

You are the boss here. As you open the cafe or come back to it, the cat girl, the barista and the doorman each greet you their own way, by your computer's clock. Young players get it too: everyone should know what it feels like to be the one in charge for a day, whether it is real or not.

### Table service

![The waitress takes an order and the barista grumbles](docs/screens/table-service.png)

### A gift a day, and a shine

Select **GIFT** once a day for 30 coins (60 on holidays). **POLISH 40** spends 40 coins to make the cafe sparkle, with each sale earning one coin more until midnight. It is optional: nothing wears out if you skip it.

![The gift and polish buttons beside your coins](docs/screens/gift.png)

### Visitors and the gate

Newcomers wait at the gate until you say hello. Their picture starts blurred, and the doorman turns blocked people away.

![Visitors waiting at the gate](docs/screens/gate.png)
![Greeting a visitor](docs/screens/greet.png)
![The doorman](docs/screens/doorman.png)

### Profile cards

Open a visitor's card, and look round their cafe if they chose to share it.

![Profile card](docs/screens/card.png)
![Another player's cafe](docs/screens/their-cafe.png)

### The guest book

![Guest book](docs/screens/guest-book.png)
![Recipes](docs/screens/recipes.png)
![Passport](docs/screens/passport.png)
![Achievements](docs/screens/awards.png)
![Fourteen ladders, 1 to 100 times](docs/screens/awards-ladders.png)
![A visitor's cafe record](docs/screens/record.png)

### Walk around, sit and order

Walk around in third or first person, or fly the free camera. Walk up to a free chair and sit down (X, or click **SIT DOWN**) and **RING BELL**, the little one on your table. The cat girl comes over to ask, you pick from the menu, and she brings it to you. (Visitors are served as before, without ringing.) Then **THANK HER**, or punch her. You get your order either way.

![Third person](docs/screens/camera.png)
![Free camera](docs/screens/free-camera.png)
![Ordering at your own table](docs/screens/order.png)

### The bakery case

The right-hand end of the counter is a glass case of cakes, cupcakes, donuts, bread, brownies, cookies and pie.

### Dimming the lights

**LIGHTS**, under **CUSTOM** at the top right, opens a slider: **FULL**, **SOFT**, **LOW**, **DUSK** and **CANDLES**, where only the candles on the tables light the room. Drag it, use the minus and plus buttons, or press left and right (or L1/R1). It applies to the main screen and while walking about, and is remembered.

![The light slider at dusk](docs/screens/lights.png)

### The kitchen

Behind the counter is a doorway marked **KITCHEN**. Walk round the end of the counter to it (the free camera can just fly up) and press **KITCHEN**. In there a **pastry chef** works a round: gathering at the fridge, kneading, baking, cooking and plating, then carrying a tray out through the doorway to stack the bakery case, which fills up as they go (you can watch it from the main screen too). You can **BAKE** at the oven (scone, cake, brownie, cookie) or **COOK** a breakfast sandwich at the stove; what you make is set out on the prep island. It is for the fun of it: nothing is charged or sold. **CUSTOM** (top right) lets you move the fridge, oven, stove, sink and prep island (the chef follows them), add decorations bought with the cafe's coins, recolour or store them, and buy new wall tiles and floors. The door marked **CAFE** takes you back. Staff only, so customers stay out. The breakfast **SANDWICH** is on the menu too.

![The kitchen](docs/screens/kitchen.png)

### Throwing and breaking things

Walking about in any view, **TAKE CUP** off a table and **THROW** it (X or a click, and L1 or R1 except in the free camera, where they are the lift). Aim roughly at a window or the bakery case and it finds it: the glass shatters with a crash, shards fly and settle on the floor, and you can **TAKE GLASS** and throw that too. Everyone is shocked and says so (the cat girl goes **EEEK!**). A cup that hits someone gets a word from them. New cups turn up after half a minute, and the windows and case are mended the next time you come in. It follows the **ROUGH PLAY** switch in SETTINGS, which a child's account can only use with a parent's say-so.

### Chess on the patio

Sit at the patio table with the board. Ring the bell there and the cat girl comes out with the offer: **PLAY CHESS**, something from the menu, or **NO THANKS**. The board is seen from above, with your coffee beside it. Full rules (castling, en passant, crowning, checkmate and the draws), a **GENTLE** or **SHARP** opponent, **TAKE BACK**, and your game is kept while Deckpass stays open. Pick with the d-pad and A, the mouse or the trackpad.

![Chess on the patio](docs/screens/chess.png)

### Journal and calendar, in the world

The other patio table has your game journal on it, by one of its chairs: sit there and **OPEN JOURNAL**. Inside, a wall calendar showing today hangs on the left wall: walk up to it and choose **CALENDAR**. Both open the same screens as the main screen's buttons, and closing them puts you back where you were. Neither is ever shared.

### Deckpass Maintenance (for testers): coming soon

**Not in the 0.2.0 download yet.** It is undergoing crucial critical maintenance. This is what it will do:

A **separate program** for researching the StreetPass revival on PC hardware. It is its own AppImage, **Deckpass-Maintenance**, not part of the game: the game keeps no record of its own.

Run it beside Deckpass and press **START RECORDING**. While you play, it records what passing does: **PASS = TRUE** or **PASS = FALSE**, the step where it stopped, what the radio could see, and crashes. It stops by itself after ten minutes. You can leave out what kind of device this is, and which system it runs, and it remembers your choice. Choosing NO deletes the saved log, so it asks you to press a second time.

It keeps one small compressed file (`debug-log-steam-deck.txt.gz`, `debug-log-pc.txt.gz`, or plain `debug-log.txt.gz` if you leave the device type out) in the game's data folder, `~/.local/share/deckpass/`. It has no names, games, plans or journal, and Bluetooth addresses are blanked. Nothing is sent anywhere: attach it to a bug report yourself, and delete it when you like.

It is for Linux and Steam Deck. In Game Mode, running it beside the game has not been tried.

![Deckpass Maintenance](docs/screens/maintenance.png)

### Passing didn't work? Send a report

Your logs are how passing gets fixed. It takes about ten minutes and you need two devices running Deckpass. **This needs Deckpass Maintenance, which is coming soon.** Until it arrives, you can still open an issue and describe what happened.

1. Start **Deckpass** on both devices.
2. On **both**, start **Deckpass Maintenance** and press **START RECORDING**.
3. Leave them alone for ten minutes. Recording stops by itself.
4. On each device, find the log: a file called `debug-log...txt.gz` in `~/.local/share/deckpass/` (the tool is for the Linux AppImage). On Linux and Steam Deck it is a hidden folder: in the file manager, press **Ctrl+H** to see it.
5. [Open a new issue](https://github.com/theStyleWithin/Deckpass/issues/new), attach both logs, and say what the two devices are, whether they passed each other, and anything odd you saw (such as a Bluetooth popup).

Issues are public, so attach only the log files, and nothing else from that folder: the other files there hold your profile and saves. If you only have one device, its log still helps.

### Spotted something? Suggest a fix

The source is public so people can check it, and fixes are welcome, especially from anyone who knows Bluetooth.

1. Read the [passing diary](docs/PASSING_DIARY.md) first, to see what has been tried.
2. [Open an issue](https://github.com/theStyleWithin/Deckpass/issues/new). Say which file or diary entry it is about, what you think is wrong and why. A guess is fine if you say it is one.
3. If you change the passing code, run `python3 tools/passing_stress.py` and say what it showed.

What you send to be included comes under the project's [license](LICENSE.md) (section 1, "Contributor"), unless you say in writing that it does not.

### Controller

The **CONTROLLER** tab under **SETTINGS** shows what is plugged in and lets you set two things separately: what you are holding (so the hints name the buttons printed on it) and how its buttons act. Hold an Xbox pad but like the Nintendo way? Set **BUTTONS ACT** to **NINTENDO** and confirm moves to the right hand button. Below that you can move any of the seven main buttons: pick the line, press the button. Keyboard keys are not changed. The layout is much the same all through the game (the pottery has its own, on the **POTTERY** tab of the map): **A** presses what is lit (and jumps on your feet), **B** goes back, **X** uses or removes, **Y** is the camera (paint while customizing), **L** and **R** go to the previous or next thing, and **START** opens **CUSTOM** and finishes it (at the pottery wheel it leaves). The triggers (**LT** and **RT**, or **L2/R2**, **ZL/ZR**) are used only at the pottery. **BUTTON MAP** draws each controller (Xbox, PlayStation, Nintendo, Steam Deck, and the keyboard) with what every button does, following your settings, with a tab for each part of the game: main screen, on foot, seated, chess, custom, kitchen, pottery, the telescope, the guest book, journal and dates, music, closet and the other menus.

**Everything works from a controller:**
- **CUSTOM** (the cafe): **View/Back** steps through the furniture one piece at a time, even where pieces overlap.
- **Guest book:** **Y** steps through every button, so a sticker can be reached wherever it sits.
- **Music player:** **-10 SEC** and **+10 SEC** skip within your own songs, on formats that can be skipped (not WAV).
- **Other pads:** a bundled list covers many pads the game would not otherwise know, and it says so if it still can't read one. A slightly drifting stick is ignored.

![The controller screen](docs/screens/controller.png)
![The button map](docs/screens/button-map.png)

### Steam Deck trackpad

The right trackpad moves a pointer: press or tap it to click, hold it pressed to drag. Only one pointer shows: if your system's own is moving, Deckpass hides its own. Deckpass reads the pad itself, because the library that reads the Deck's buttons switches the trackpads off while a game is open. If you launch through Steam, your Steam controller layout decides what the trackpads do instead: set the right one to *Mouse*.

### The patio

The door between the two front windows, marked **PATIO**, opens onto an outdoor lounge that wraps round the cafe in a U: a wide deck across the front and a walk down each side (never behind the kitchen), with the painted fantasy valley all the way round. It is made for winding down after a game. The valley has banks of cloud and snow peaks, floating isles, a waterfall into a rippling lake, log villages and meadows where you can pick out cel-shaded blades of grass, hazier and smaller the farther off they are. It follows your computer's clock and calendar (four hours of the day, four seasons):

- **Everyone gets served.** The cat girl reaches every guest; you go to the front of her line. Sit a while on the patio without ringing and she comes out anyway.
- **Spring:** blossom and petals, and rain at night.
- **Summer:** deep green, with fireflies after dark.
- **Autumn:** gold and red, falling leaves and rain.
- **Winter:** snow, and the lake freezes over.

You can hear the falls in the distance, and nature by the hour and season: a dawn chorus, cicadas, evening frogs and crickets, an owl at night, rain, winter wind and the ice creaking. All of it is made in code and heard only while you are out there (**SETTINGS**, **SETTINGS** again, turns nature, the waterfall or all game sounds off). You cannot walk out into the valley; it is there to look at. **SIT DOWN** at any table and **RING BELL**: the cat girl comes out to ask what you would like, takes it back with her and brings it out, stopping a step back so your view stays yours. She leaves you be until you ring. The **CAFE** door takes you back in, the windows either side of it look into the cafe as it is right now, and each side wall has one too. The mischief works out here too: take a cup off the patio table and throw it, or punch the glass, and they hear it inside. Indoors a punch breaks the windows and the display case as well (the same **ROUGH PLAY** switch). The side and front walls inside now have windows of their own.

![The patio door between the front windows](docs/screens/patio-door.png)
![The patio wrapping round the cafe](docs/screens/porch-around.png)
![The patio in spring](docs/screens/porch.png)
![The bell at the chess table](docs/screens/porch-bell.png)
![Summer](docs/screens/porch-summer.png)
![A summer night](docs/screens/porch-night.png)
![Autumn, in the rain](docs/screens/porch-autumn.png)
![The patio in winter, the lake frozen](docs/screens/porch-winter.png)
![Every season at every hour](docs/screens/porch-seasons.png)

There is no back button while walking about, so a stray press of B cannot throw you out. The way home is at the **WAY HOME** signpost on the patio: **MAIN SCREEN**, then choose **STAY** or **MAIN SCREEN**. A customer gets waved off on the way. (Visiting a friend's cafe, their front door leads straight back.)

#### The telescope

A telescope stands at the front rail. Walk up, choose **TELESCOPE**, and aim round the night sky with the stick, the arrows or a drag: a river of stars, shooting stars, a ringed planet, a comet, tonight's moon in its real phase, and all 88 real constellations, drawn from the real positions of their stars. Aim at one and its lines and name appear; the ones you find stay drawn, are counted and earn a sticker for your passport, and a little arrow at the edge of the view points to the nearest one still to find. By day only the pale moon shows. It can be moved, stored or painted with **CUSTOM** like any other piece.

![Finding a constellation](docs/screens/telescope.png)

#### The patio cat

A cat sleeps on the front rail, straight out from the door. Walk up and choose **PET CAT**: it wakes, looks up at you and purrs. Or choose **CATNIP**: it flops on its back and bats at nothing for a while, then dozes off again.

Be nice and it takes to you: the **ACTIVITY** page's **MOMENTS** view shows how much the cat likes you, up to five hearts. The more hearts, the better the chance that, while you are out there, it hops down, trots over, says **MEOW**, and goes back to sleep on its rail. Pet it while it is with you if you like; after a few pets, or as soon as you walk away, it heads home. Pick its coat (ginger, tabby, black, white or calico) or send it off under **CUSTOM**, `CAT`.

![The patio cat](docs/screens/porch-cat.png)

#### Make the patio yours

**CUSTOM**, top right out on the patio, shows the deck from above. Drag a piece, or pick it and use the D-pad. Buy and place tables, plants, decorations and seasonal things; move, **PAINT**, **STORE** and **UNDO** them; and choose the chairs, deck boards, cafe walls, awning, rails, mats and string lights. It spends the cafe's coins and has its own storage, and a patio holds up to 48 pieces. The first table keeps your journal and the second the chess board, so the patio always has at least two.

![Arranging the patio from above](docs/screens/porch-custom.png)

If you share your cafe on your profile card, your patio goes with it: **THEIR CAFE** on a visitor's card has a **PATIO** button, where their patio can be walked and sat in. Nothing can be ordered, rearranged or broken there.

### Settings

**SETTINGS**, top left of the main screen, holds **PROFILE** (your card, name and setup), **SWITCH PROFILE** and **SETTINGS**, with tabs for **SOUND** (nature sounds, the waterfall, all game sounds), **MUSIC** (the music player, also still on the main screen), **BACKUP**, **PARENT**, **CONTROLLER**, **TIME** (real time or a fast day cycle) (plus **DEMO** in a demo run). Every tab also has the **ROUGH PLAY** switch, and **ADD TO STEAM** when it is offered. On the main screen, **CUSTOM** arranges the cafe and **LIGHTS** under it dims the lamps. **HIDE MENU** near the top left (or **View/Back**, **G** on a keyboard) puts the menu away so you can look at the cafe; **SHOW MENU** brings it back.

![Behind the SETTINGS button](docs/screens/settings.png)
![The sound switches](docs/screens/sound.png)

### On-screen buttons

While walking about, the sticks (or the arrow keys, with A and D to turn) move you about, and the **D-pad** picks among the buttons at your feet, such as PAT HER or SIT DOWN (press **up** to reach the camera and CUSTOM buttons at the top); **A** presses the one you picked. Move or look and A goes back to jumping. If what **X** would do has only just changed, that press is ignored, so a late press does nothing by mistake. In the free camera the sticks ease in and out, turning does not tilt by accident, and clicking the right stick (**R3**, or M on a keyboard) sets the view level again.

### Customer mode

**CUSTOMER**, above QUIT on the main screen (HD look), walks you in through the door in the free camera as a guest and not as the boss. The waitress welcomes you; go up to a free chair, **SIT DOWN**, ring your table's bell, and you are handed a menu card: four drinks and five bakes, a picture and a line about each, and a special of the day. Pick with the D-pad or a click, or put the card down to look around. When it arrives, you pay from your own wallet (on the house if you are short), and take it in four sips or bites: the cup drains, or the bake loses a bite each time. Leaving from the patio gets you waved off. It is the start of a fuller visit. There is no real money anywhere in Deckpass, and there never will be.

### Payday

All play money. What visitors spend is the cafe's takings. Once a week the barista, the waitress, the doorman and the pastry chef are paid 100 coins each, and then you take your salary: half of what the week's takings left after wages. Your wallet is separate from the cafe's coins: the cafe's money goes on decorating, yours on treating yourself in customer mode. The books are on the guest book's **PROFIT** tab.

### Head pats

Get close to the waitress, in any of the three views, and a **PAT HER** button appears: D-pad to it and press **A**, press **X** (**Y** on a Nintendo pad), or click it. She closes her eyes and purrs, then tells you how she feels about it. Mostly she loves it, and she never gives the same answer twice running.

On the main cafe screen (HD look), **click her once** to pat her; press and hold still lifts her off the floor, as with anyone else.

### Jumping

On your feet, in first or third person, you can jump: **A** or Space. Hold it for a higher jump, and jump again as you land to go higher still. Hop up on the tables and walk along them, or vault the clerk's counter. Hold the punch button while moving to run. Land on someone's head to bounce off it (hold jump to bounce higher): their head squashes and wobbles, and they let you know what they think. Bouncing follows the **ROUGH PLAY** switch too. It is the same job on every controller: the button that confirms jumps, and the back button only goes back.

### Letting off steam

Press X to punch whoever is in front of you (or click, or use L1/R1). Left and right take turns; L1/R1 (Q/E) pick a hand, and holding the punch button keeps them coming. They stagger, see stars if you keep going, tell you what they think and walk back to what they were doing. It is cartoon slapstick: no blood, nobody stays hurt. On the main screen you can also pick anyone up and let go: drag them with the mouse, or click the left stick (Z), carry them with the D-pad and press A. The guest book's **ACTIVITY** page keeps score. Its **MOMENTS** view counts the rest: patio visits, minutes outside and views enjoyed, stargazing and constellations found, chess games and results, windows and cases broken (by fist or by cup), cups thrown, head pats, cat pets and catnip, head bounces and kitchen bakes. All of it stays on your device.

**Don't like the rough stuff?** **SETTINGS** has a **ROUGH PLAY** switch for punching, lifting, throwing and smashing. Anyone can turn it off.

**For parents:** on child accounts rough play is off unless you turn on **ALLOW ROUGH PLAY**, and even then the waitress only offers **THANK HER**. A little table manners never hurt.

![A punch lands on the doorman](docs/screens/punching.png)
![The doorman dangling above the tables](docs/screens/lifted.png)
![The activity page keeps score](docs/screens/activity.png)
![The patio, chess and broken glass, counted](docs/screens/moments.png)

### Day, night and seasons

The windows follow your computer's clock: sunrise, a bright day, an orange sunset and night, with sunlight slanting across the room while the sun is up. The seasons follow your date and your half of the world: snow in winter, petals in spring, fireflies on summer evenings, falling leaves and rain in autumn. Holidays bring string lights in December, fireworks for New Year, bats for Halloween and hearts for Valentine's.

There are seasonal outfits in the CLOSET and a **SEASON** shelf in the catalogue, available all year, and fourteen original lofi tracks, three of them fantasy-land ones with harp, flute and strings. With **BY SEASON** on (in MUSIC) the cafe picks the track for the season or holiday.

![Daytime in the cafe](docs/screens/daytime.png)
![Snow outside in winter](docs/screens/winter.png)
![The SEASON shelf in the catalogue](docs/screens/season.png)

### Calendar and game nights

Select the clock or **DATES**. Every effect has its own ON/OFF switch, and the 12 or 24 hour clock lives there too.

- **Plan your game nights:** pick a day, set the time and write a line such as *PLAY PALWORLD WITH JOHN*. You get a system notification and the chime, also with the cafe closed while passing is on. Steam's Game Mode may not show desktop notifications, so there you may only hear the chime.
- **Game diary:** each day is marked with the one Steam game you played most recently that day. Switch it off with **GAMES ON CALENDAR** and the calendar keeps working.
- **Never shared over Bluetooth:** plans, times and your game diary stay on your device. See [what is and is not shared](docs/SHARING.md).

![The calendar](docs/screens/calendar.png)
![A plan on the calendar](docs/screens/plans.png)

### Game journal

Select **JOURNAL** (under **DATES**, or on the calendar) to save the moments in your games you want to remember, and to note where you are stuck so you can come back to it.

- **Tag each entry with a game** from your installed Steam games, or type a name for anything else, then filter the journal by game.
- **Mark it MOMENT or STUCK** and show just your memories, or just what you still need to get past.
- **Add a PNG screenshot** from your Pictures, Screenshots or Downloads folder and view it full size. Deckpass keeps its own copy and never changes the original. Steam saves JPG by default: turn on its uncompressed screenshot copy and point it at your Pictures folder.
- **Never shared over Bluetooth**, the same as the calendar. A backup carries your entries, and as many screenshots as fit (about 40 MB, newest first).

![The game journal](docs/screens/journal.png)
![An entry with a screenshot](docs/screens/journal-entry.png)

### Make it yours

**Lounge and arcade:** a couch and a lounge chair, and an arcade corner with pinball, a claw machine, air hockey and a racing cabinet, all under DECOR. A new cafe starts with two tables a side.

**Townsfolk:** when it has been quiet for a while, the cafe's own regulars drop in: Pip, Otto, Juniper, Marlow, Beatrix and Felix, each with their own way of talking and a usual order. Some sit out on the patio afterwards. Put a plant or ornament in front of a chair indoors and they won't sit there: the next one in asks who put it in the way, the cat girl comes over, apologises and bows, and then they either take a spare seat or head home, as their character would (grumpy Otto usually goes, sunny Pip usually stays). People you really pass always come first, and only they get the little handheld floating over their heads.

![The cafe's own regulars have dropped in](docs/screens/townsfolk.png)

**Solid ground:** past the patio rails the cafe stands on a wooded shore that runs out to the lake, and changes with the season and hour. A few deer graze out there.

**Look in 3D:** press **3D** in CUSTOM (cafe or patio) to fly round what you are arranging. Y flips through ready-made angles (front, the sides, from above, eye level), and B carries on arranging.

**Build in 3D** (the cafe): in that view press **BUILD** (**X**). A grid appears on the floor, the lamps come up, and the camera follows what you move. The left stick or D-pad steps one square the way you are looking, the right stick goes round, **A** picks up and puts down, **L1/R1** turn, **X** puts away, **Y** brings something out of storage, and **B** cancels or finishes. With a mouse, click or drag a piece. The same rules as CUSTOM apply; buying and painting stay there.

![Building in 3D](docs/screens/build-3d.png)

![Looking round the cafe in 3D](docs/screens/look-3d.png)
![Looking round the patio in 3D](docs/screens/look-3d-patio.png)

**Two doormen:** each takes half the day. Be in the game at **2 PM** to see one take over from the other; the one off duty takes a break out on the patio. He likes his own company: go looking down the right arm of the deck, by the furthest table, and expect him to grumble if you bother him. Don't want to wait? **SETTINGS > TIME** switches the day and night cycle between your computer's real time and a fast one (an hour every minute, starting at 1 PM). The clock on screen always shows your real time.

**Walkways:** tables can't be placed where they would close the way round either end of the counter, so you can always get to the kitchen.

**Room at the back:** past either end of the counter, tables and furniture can go right up to the back wall. Tall plants and smaller tall ornaments can also go behind the counter, which hides their lower half.

**Turning things:** in any CUSTOM screen, pick **TURN** and then a piece, right-click it, or press L1/R1 while you carry it. Round tables look the same from every side, so they don't turn.

Arrange and decorate the cafe, dress up, play your own music or the cafe lofi, and cheat if you want to.

![Arrange mode](docs/screens/arrange.png)
![The catalogue](docs/screens/catalogue.png)
![Trying on wings and a crown](docs/screens/closet.png)
![Music player](docs/screens/music.png)
![The cheats screen](docs/screens/cheats.png)
![Display options and minimize to tray](docs/screens/display.png)

### Setup and family

Every game starts hidden. When you show one that looks violent or adult, Deckpass suggests keeping it hidden. It goes by the game's name, so it can miss some, and the choice stays yours.

![Picture, name, status, cafe name, device and OS](docs/screens/setup-you.png)
![Making the little figure that visits other cafes](docs/screens/avatar.png)
![The built-in keyboard](docs/screens/keyboard.png)
![Choosing which games to show, with a nudge about violent ones](docs/screens/setup-games.png)
![Export and import](docs/screens/backup.png)
![Parental controls](docs/screens/parents.png)
![Ticking parent or guardian](docs/screens/parent-tick.png)
![Who's playing](docs/screens/who-is-playing.png)
![Your family](docs/screens/family.png)
![A child's play time](docs/screens/play-time.png)

## What's in it

- **One SETTINGS button:** your profile, switching profiles and the sound switches live behind it.

- **Show off a little, if you like:** `ON MY CARD` on the ACTIVITY page puts five totals on your card (achievements, glass broken, chess games and wins, patio visits). Off until you turn it on, and never from a child's profile.

- **Light on your device:** the Linux download is about 66 MB, and the cafe draws at half rate while another window has your attention.
- **A living calendar:** day and night, seasons and holidays by your computer's date, each switchable, plus game-night reminders that are never shared.
- **A game journal** with PNG screenshots, tagged by game, for the moments you want to keep and the places you got stuck.
- **Sit, order and let off steam** in the camera views.
- **Passing over Bluetooth**, even while you play a game. No internet required, and no Wi-Fi passing. A sleeping Deck can't pass.
- **An HD-2D cafe:** a painted, lamplit room with rain on the windows and little pixel people at the tables. Select a person to open their card. `HD: ON/OFF`, under `DISPLAY` at the top left, switches back to the classic flat look.
- **Table service:** once the doorman lets someone in, they walk to a seat, a cat-girl waitress takes their order to the counter, and brings it back to their table. She stops while you have a menu open. (HD graphics only.)
- **Be a goofball:** hold the mouse button (or a finger) on anyone to pick them up, drag them around the cafe and let go. They object. (HD graphics only.) Just for giggles: no real people were harmed in the making of this mindless mouse-dragging fun.
- **Cafe activity:** the guest book's `ACTIVITY` page counts how often each character has been picked up and dropped. Parents can see a child's from the play time screen. It stays on this device.
- **Dress up:** the `CLOSET` has 20 hair styles, 20 hair colours, 34 kinds of headwear, glasses, outfits, shoes, ears, wings and other things for your back, and 15 borders for your profile picture, bought with the same coins. Skin tones are free. Trying things on costs nothing.
- **Walk around inside:** the `CAMERA` button (HD graphics only) gives you third person, first person and a free camera while the cafe carries on, still in the HD-2D look. You can also `WALK IN` to a cafe you visit from someone's card.
- **Make it yours:** 13 tables, 11 plants, 22 decorations, 10 chair colours, 10 floors, 10 walls, 7 curtain colours (or none), 8 lamp colours, 10 paints and 10 things for the counter, all bought with coins you earn in the game.
- **Built-in cheats:** for people who don't care about gaming ethically. Free mode, infinite coins, big heads and more. A child's account only gets them if a parent allows it, and never gets mods or plugins.
- **A doorman with attitude:** he glares, smirks and tells strangers they shall not pass.
- **A cafe with a life of its own:** visitors blink, hop, hum, nod off, chat across the table and get up to order. Everything they say is written into the game, never typed by a stranger.
- **Share your cafe (off unless you switch it on):** put your furniture and colours on your card so people can look round. In `CUSTOM`, select `LAYOUTS`, then `CAFE ON MY CARD`. Then on a visitor's card, `THEIR CAFE` shows theirs.
- **Make your visitor:** build the little pixel person that walks into other people's cafes (skin, hair, eyes, clothes and an extra). Under `SETTINGS`, `PROFILE`, select `MY VISITOR`. Your profile picture stays too.
- **Display:** fullscreen, windowed or borderless, under `DISPLAY`. In Steam's Game Mode, Steam decides the screen.
- **Profile cards:** your own picture and name, a short status, last game played, favorites and what you've played most lately.
- **Show off your rig, lightly:** your card can say what you play on (Steam Deck, Steam Machine, Steam Frame, ROG Ally, Legion Go, AYN Thor or PC) and your OS. No graphics card, processor or memory details. Each can be hidden, and parents can lock both.
- **Add to Steam:** when you run the AppImage, `ADD TO STEAM` (bottom left of `SETTINGS`, `SETTINGS`) puts Deckpass in your Steam library. (Do this from desktop mode on a Steam Deck.) Keep the AppImage where it is afterwards, because the shortcut points to it.
- **Backup:** `SETTINGS`, `SETTINGS`, then the `BACKUP` tab exports your profile, or all adult profiles, to one `.deckpass` file in Downloads and imports it on another device (put the file in Downloads there). The cafe, guest book and settings go with it. Child profiles are never included, and other adults' PIN-locked profiles are exported from inside each one. **Keep the file private:** it lets whoever has it pass as you. Use it on one device at a time.
- **Simulated passing:** a parent can switch on pretend, family-friendly visitors for chosen accounts. See [Parents: read this first](#parents-read-this-first).
- **A gate for visitors:** newcomers wait outside until you greet them or let everyone in. A doorman of our own turns blocked people away, and they never learn about it.
- **Private by default:** every game starts hidden. You choose what people can see.
- **Safe for families:** strangers start blurred, with parental controls and blocking of people or games. See [Parents: read this first](#parents-read-this-first).
- **Family profiles:** up to 6 people on one device, each with their own cafe, visitors and card. Parents hold the PIN and can see how long a child played.
- **Recipe swap:** visitors bring an ingredient. Collect them to put new dishes on the menu, which earn more coins.
- **Cafe passport:** a book of blank pages you turn. Every achievement, cafe stamp and constellation you unlock becomes a sticker, and you stick it on any page, wherever you like. Drag it into place with the mouse or a finger (drag it back to the tray to peel it off), or use a controller. Your pages stay on your device.
- **Achievements:** 82 to unlock. Twenty for passing people and building your cafe, six for filling in the star map (from your first constellation to all 88), and fourteen ladders (broken glass, thrown cups, chess, patio visits, stargazing and more) with steps at 1, 10, 50 and 100 times. The ACTIVITY page keeps counting past them. Each one pays coins straight into your own wallet (25 for the cafe's twenty; 10, 25, 60 and 120 up a ladder; 10, 25, 40, 60, 90 and 200 for the six of the star map), apart from the cafe's takings. They are in the guest book under `AWARDS`. System pop-ups for them are off unless you turn them on.
- **A retro chime:** rings with achievement pop-ups and when someone arrives at your gate, once pop-ups are on. Turn it off with `SOUND` in the awards tab, or `Notification sound` on the tray icon.
- **Regulars:** pass someone again another day and the cafe tells you they're back.
- **Your cafe:** give it your own name, move furniture on a grid or freely, change chairs, floors, walls and lights, save layouts, and upgrade the counter with virtual coins. No microtransactions, ever.
- **Music:** fourteen original lofi tracks, or your own music, played from where it already is.
- **A patio to sit on:** a painted valley that changes with the hour and the season, with chess, your journal and the waterfall.
- **Your buttons, your way:** remap them, borrow another pad's layout, and see a map of what each one does.
- **Runs from the tray (desktop mode):** **Minimize to tray** (on the tray icon, or under `DISPLAY`) puts the window away while the cafe carries on; **Open Deckpass** or **Open in a window** brings it back. While passing is off there is no tray icon, so it minimizes to the taskbar instead.
- **Tray icon (desktop mode):** a light shows whether Bluetooth is on, it can switch Bluetooth on for you if you allow it, it can switch the notification sound off, and a notification counts the day's visitors.
- **Controllers:** Steam Deck and controller controls on every screen, plus touch, mouse and keyboard.

No mascot, and no Mii's. Want them? Fork it and make your own.

## Plugins, mods and your own fork

There are no official mods or plugins yet: they're open slots. `MODS` and `PLUGINS` in the cafe list what you add, and nothing runs until you switch it on. A mod changes how the game plays; a plugin adds something. Either can do anything on your device that you can, so only add ones you trust. **Children's profiles reject both.** A fork with changed code is different: check such a build before a child plays it.

**No permission needed. Don't ask, don't tell, don't brag, I really don't mind, just build.** Fork it and hand the [plugin and mod toolkit](https://github.com/theStyleWithin/Deckpass/tree/main/plugins) to an AI development agent. It has a ready prompt.

Love Deckpass but don't want a cafe sim? You're allowed to turn your fork into a different game and keep the StreetPass-style passing. Please give it its own name, `Deckpass [your name here]` or `[your name here] Deckpass`, and don't pass it off as the official one.

## Testers wanted

I'm the only developer, and I can only test on **a PC and a Steam Deck**. Deckpass needs more willing testers for other devices, and I need all the help I can get!

Before you test, you can read [the virus scan results and how builds are kept clean](docs/SCANNING.md). If a scanner flags a file you downloaded, please report that too.

| Device | Where it stands |
|---|---|
| Linux PC (x86_64) | I can test this |
| Steam Deck | I can test this |
| Steam Machine | Fitted for it from published details, including 4K screens, **needs testers** |
| Steam Frame | The ARM build is the one to try, on its flat screen. Not a VR game. **Experimental, needs testers** |
| ROG Ally, including the Ally X and Xbox Ally | Fitted for it, **needs testers** |
| Legion Go, including the Go 2 and Go S | Fitted for it, **needs testers** |
| AYN Thor, running Linux such as ROCKNIX (not Android) | Experimental build, **needs testers** |

The ROG Ally and Legion Go can use either build: Windows as they come, or Linux such as SteamOS or Bazzite. **The Windows build needs testers on all of them, and on an ordinary Windows PC.**

### Windows testers

I'm a Linux user, so I develop for **Linux first and Windows second**. There's a Windows version so that I'm not being stingy with who gets to play my games. I don't use Windows any more, so I never test on it.

Windows testers are really appreciated. If you find bugs, errors, glitches, anything game-breaking or anything that breaks the immersion, please drop by and [report what you found in Issues](https://github.com/theStyleWithin/Deckpass/issues/new).

**Found a bug on your device? [Report it in Issues](https://github.com/theStyleWithin/Deckpass/issues/new)** so I can improve things for your device. It helps to include:

- your device and operating system
- whether you were in Game Mode or desktop mode, docked or not
- what you did, what you expected and what happened
- a screenshot, or the `error.log` file if it crashed (check it for your username first). It is in `~/.local/share/deckpass/` on Linux and `%LOCALAPPDATA%\Deckpass\` on Windows

Issues are public, so leave out names, addresses and anything else private.

### A word from the developer

I think the main vision of the game is pretty much complete, and I'm quite satisfied with it. It's an appealing, charming and pretty cozy cafe game, and it's very playable. That's what matters to me.

**What's left:**
- More research, development, testing and fine-tuning to get **deck-passing** working.
- Checking that the buttons feel right and comfortable.
- Visual polish.
- Maybe a few more mini games and cute ideas, without over-packing it.

**About passing.** It has not worked between two real devices yet. I would particularly like to keep it, because the game is called Deckpass. But if we never get it to work, I might take it out, or I might leave it in even though it never works. I'm an individual, not a corporation, so I can handle this game how I please. **Simulated passing** is there as the stand-in. Some players simply won't mind whether the real thing works: they're easy to please with simulated passing and will treat it like the real thing.

## Download

Get it from the [Releases page](https://github.com/theStyleWithin/Deckpass/releases):

- **Steam Deck and Linux PCs:** `Deckpass-x86_64.appimage`
- **ARM handhelds (experimental):** `Deckpass-aarch64.appimage`
- **Windows 10 and 11, installed:** `Deckpass-Windows-Installer.zip`. Unzip it and run `Deckpass-setup-x64.exe`. It installs for you only, needs no administrator, and can start passing when you sign in.
- **Windows 10 and 11, portable:** `Deckpass-Windows-Portable.zip`. Unzip it, put `Deckpass-portable-x64.exe` where you want your saves to live, and run it. Nothing is installed. It unpacks into a `DeckpassData` folder beside itself the first time, keeps your saves there, and passes only while the cafe is open.

The Windows files are not code-signed, so Windows SmartScreen may warn that the publisher is unknown (**More info**, then **Run anyway**). Passing uses your PC's Bluetooth; some adapters can find others but can't be found.

### Packages for your distribution

The same game, packaged so it installs with a menu entry. Download the zip for your system, **unzip it**, then install the file inside. `ARM` zips are for ARM devices and have not been run on hardware.

| Your system | Download | Then install with |
|---|---|---|
| Debian, Ubuntu, Mint, Pop!_OS | `Deckpass-Debian-Ubuntu-x86_64.zip` or `-ARM.zip` | `sudo apt install ./deckpass_0.2.0_*.deb` |
| Fedora, openSUSE | `Deckpass-Fedora-openSUSE-x86_64.zip` or `-ARM.zip` | `sudo dnf install ./deckpass-0.2.0-1.*.rpm` (openSUSE: `zypper install`) |
| Arch, CachyOS, EndeavourOS | `Deckpass-Arch-x86_64.zip` or `-ARM.zip` | `sudo pacman -U deckpass-bin-0.2.0-1-*.pkg.tar.zst` |
| Other distributions | `Deckpass-AnyLinux-x86_64.zip` or `-ARM.zip` | `tar xzf deckpass-0.2.0-linux-*.tar.gz`, then `sudo ./deckpass-0.2.0-linux-*/install.sh` |
| Anything with Flatpak | `Deckpass-Flatpak-x86_64.zip` | `flatpak install --user ./Deckpass-0.2.0-x86_64.flatpak` (passes only while open) |

On SteamOS and Bazzite, use the AppImage. **Before uninstalling a package**, set passing to `OFF` in the game, so its background service is switched off too. Deckpass is not on the AUR or Flathub: the two `handoff` zips on the release are recipes for whoever wants to submit it there, and players don't need them.

On Linux, allow the file to run (in its properties, or with `chmod +x`), then open it. On a Steam Deck do this in desktop mode, then use **ADD TO STEAM** (bottom left of the settings tabs) to reach it from Game Mode. To build it yourself, run `app/build_appimage.sh` for Linux (then `linux/package.sh` for the packages) or `windows/build.sh` for Windows (see [how the Windows build works](docs/WINDOWS_PORT.md)).

## Good to know

- **Trying it alone:** start it with `--demo` to get pretend visitors. The demo keeps its own save, so your real cafe isn't touched.
- **Background service:** passing is on by default, so finishing setup adds a small service under your user. See [Removing Deckpass](#removing-deckpass).
- **Not there yet:** non-Steam games, in setup and in the game diary.

## Removing Deckpass

**On Windows:** uninstall **Deckpass** from Settings, Apps. It asks whether to delete your saves too. For the portable copy, close the cafe and delete the exe and its `DeckpassData` folder.

**On Linux:** this removes the game and all its data, for every profile. It can't be undone. In desktop mode, choose **Quit** on the tray icon and close the game, then:

1. Stop and remove the background service:

```bash
systemctl --user disable --now deckpass-passing.service
```

```bash
rm ~/.config/systemd/user/deckpass-passing.service
```

2. Delete the data folder (cafes, visitors, profiles and settings):

```bash
rm -r ~/.local/share/deckpass
```

3. Delete the AppImage, and its shortcut if you added it to Steam.

Your own music and pictures are not touched.

## Design

See the [design doc](docs/DESIGN.md). The early mockups and decisions are in the [design pull request](https://github.com/theStyleWithin/Deckpass/pull/1), and how the game was first built is in the [game pull request](https://github.com/theStyleWithin/Deckpass/pull/2); both are merged.

## License

[REE Open Source License 2.0](https://github.com/theStyleWithin/REE-Open-Source-License-REE-1.0-). Third-party software used by Deckpass keeps its own license. The pixel letters are from font8x8_basic by Daniel Hepper, which is in the public domain.

**Star chart:** the constellation data in `app/sky_data.py` comes from [d3-celestial](https://github.com/ofrohn/d3-celestial) by Olaf Frohn, BSD 3-Clause licence (full text in that file).

**Controller list:** `app/gamecontrollerdb.txt` comes from [SDL_GameControllerDB](https://github.com/mdqinc/SDL_GameControllerDB), zlib licence (in that file).
