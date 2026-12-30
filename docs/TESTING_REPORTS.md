# Testing reports

What each round of testing found and what was done about it, newest work at the end. It grows as more reports come in.

**Who tested:** AI agents (Claude), running the game in code with simulated controllers, mouse and keyboard, and looking at screenshots. **No real controller, Steam Deck or Bluetooth hardware was used.** "Fixed" means fixed and checked that way. How it feels in your hands still needs a person. Fixes arrive with the next version; the 0.1.0 download does not have them.

See also the [passing diary](PASSING_DIARY.md) and the [VirusTotal history](SCANNING.md).

## 30 December 2026

### Controller mapping audit

| Found | State |
|---|---|
| Sticker screen named the wrong buttons; pottery told pad users to use arrows and a mouse | Fixed |
| A pad the game did not know was silently dead | Fixed: a bundled mapping list, and a message |
| A drifting stick could scroll menus for ever | Fixed for drift up to half way |
| A PlayStation or Nintendo pad on a Deck showed Deck button names | Fixed |
| Lifting people and skipping in songs needed a mouse | Fixed |

### Every screen by controller

No crash found over thousands of random button presses.

| Found | State |
|---|---|
| The cafe sign could not be reached while the POLISH button showed | Fixed |
| Overlapping furniture, and some placed stickers, could not be reached | Fixed |

### Visual glitches

| Found | State |
|---|---|
| The "WAY HOME" signpost was unreadable | Fixed |
| Wrong door hints in the kitchen and in a visited cafe | Fixed |
| The patio title was drawn under the furniture | Fixed |
| A speech bubble hid under a button tag | Fixed |
| Six README pictures were out of date | Retaken |

### Crashes and saves

No crash found in normal play. These needed a damaged file, a wrong clock or a power cut.

| Found | State |
|---|---|
| An unreadable profile file made the game delete that whole extra profile | Fixed: it is kept |
| A damaged kitchen or unknown ingredient in a save could crash the game | Fixed |
| A power cut could reset the cafe | Fixed: the save is flushed to disk |
| Weekly payday stopped after the clock had been far ahead | Fixed |
| Damaged journal, plans or guest book files were overwritten | Fixed: set aside as `.broken` |

### Pottery: playtester, controls mapper and finetuner

| Found | State |
|---|---|
| Shaping was coarse and stiff | Smoother: finer presses that speed up when held, the pot eases into shape |
| Painting took one press per dab | Hold A and move to paint a line |
| Pressing A twice could fire a pot by accident | Fixed |
| One hold made a dozen undo steps | One hold is one undo |
| The game's button map has no pottery page | Being worked on |
| The porch hint is wrong while holding a pot | Being worked on |
| The README's auction day sentence is wrong | Being worked on |
| A long hold leaves the pot heavily lopsided | Being worked on |
| The JUG shape gives a spout rim before it is unlocked | Being worked on |
| Pressing B during the auction show skips the rest (coins are already paid) | Open |
| No sounds for shaping or painting | Open |

### Patio and extras playtest

No crash or blocker found.

| Found | State |
|---|---|
| The telescope shows a blank blue circle by day | Being worked on |
| The button map is wrong for the guest book | Being worked on |
| One music switch has two names | Being worked on |
| A deer can look perched on the sleeping cat | Being worked on |
| README slips: missing pottery and TIME tabs, the patio button path, the ladder count, star map pay | Being worked on |

### Button mapping check

No screen traps the player.

| Found | State |
|---|---|
| The button map has no pottery page, so the triggers are shown nowhere | Being worked on |
| The map says some buttons do nothing when they do (main screen, guest book) | Being worked on |
| The README says the layout is the same everywhere; pottery differs | Being worked on |
| The auction and shelf are only reached through MORE with a pad | Open |

### Indoor cafe playtest

| Found | State |
|---|---|
| Messages cover the buttons on a visitor's cafe | Being worked on |
| Old "someone is at the gate" messages linger | Being worked on |
| Wrong way-out hint in the kitchen | Being worked on |
| Simulated visitors at tables open no card and are not labelled there | Being worked on |
| An unblock hint can point to a hidden button | Being worked on |
| README counts and claims that are wrong (throwing, menu, decorations, headwear, borders, child blocking) | Being worked on |

### Still working

A whole-game finetuner is going through the items above. Nothing marked "being worked on" is in the game yet.
