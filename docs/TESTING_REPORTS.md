# Testing reports

What each round of testing found and what was done about it, newest work at the end. It grows as more reports come in.

**Who tested:** AI agents (Claude), running the game in code with simulated controllers, mouse and keyboard, and looking at screenshots. **No real controller, Steam Deck or Bluetooth hardware was used.** "Fixed" means fixed and checked that way. How it feels in your hands still needs a person. Fixes arrive with the next version; the 0.1.0 download does not have them.

See also the [passing diary](PASSING_DIARY.md) and the [VirusTotal history](SCANNING.md).

## Final results

![Final test results: 37 fixed, 1 reduced, 5 open or left as is](screens/final-results.png)

## Round 2, before release

Started 30 December 2026, while the tester tries the final build. The testers from round 1 go through the game again, and two new agents, an investigator and a planner, research the one virus scanner flag. Results are added here as they come in. There may be no way to clear the flag, and nothing will be hidden or disguised to try.

## VirusTotal, final build

| Found | State |
|---|---|
| 1 of 64 scanners (Microsoft, `Trojan:Script/Wacatac.B!ml`) flags the final AppImage | Build kept, treated as a false positive: code parts scan clean on their own, though that is not proof ([details](SCANNING.md)) |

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
| The game's button map has no pottery page | Fixed: a POTTERY page with the triggers |
| The porch hint is wrong while holding a pot | Fixed |
| The README's auction day sentence is wrong | Fixed |
| A long hold leaves the pot heavily lopsided | Reduced by half, not gone; needs a person to feel it |
| The JUG shape gives a spout rim before it is unlocked | Fixed: a plain rim until unlocked |
| Pressing B during the auction show skips the rest (coins are already paid) | Not changed: coins are already paid and skipping is intended |
| No sounds for shaping or painting | Open |

### Patio and extras playtest

No crash or blocker found.

| Found | State |
|---|---|
| The telescope shows a blank blue circle by day | Fixed: it opens on the moon |
| The button map is wrong for the guest book | Fixed |
| One music switch has two names | Fixed |
| A deer can look perched on the sleeping cat | Not changed: cosmetic |
| README slips: missing pottery and TIME tabs, the patio button path, the ladder count, star map pay | Fixed |

### Button mapping check

No screen traps the player.

| Found | State |
|---|---|
| The button map has no pottery page, so the triggers are shown nowhere | Fixed |
| The map says some buttons do nothing when they do (main screen, guest book) | Fixed |
| The README says the layout is the same everywhere; pottery differs | Fixed |
| The auction and shelf are only reached through MORE with a pad | Open: needs a control design choice |

### Indoor cafe playtest

| Found | State |
|---|---|
| Messages cover the buttons on a visitor's cafe | Fixed |
| Old "someone is at the gate" messages linger | Fixed |
| Wrong way-out hint in the kitchen | Fixed |
| Simulated visitors at tables open no card and are not labelled there | Open: more than polish |
| An unblock hint can point to a hidden button | Fixed |
| README counts and claims that are wrong (throwing, menu, decorations, headwear, borders, child blocking) | Fixed |

### Final finetuning

The fixes above were reviewed, then all the headless tests and the sharing rules check passed.

### Speed and size

Measured in a cloud container, **not on a Steam Deck**.

| Measure | Result |
|---|---|
| Download (AppImage) | 66 MB |
| Memory while running | about 91 MB |
| Main screen at rest | about 18% of one core |
| Slowest screen (patio) | about 10 ms a frame, against 33 ms available at 30 frames a second |

Stronger packing was tried and saved only 1 MB, so it was left alone.

## Round 3, pot features (31 December)

Four testers on build `6e93f0be`: pottery, walking the rooms, profiles and saves, controls.

| Found | State |
|---|---|
| X destroyed a carried pot in first person or free camera | Fixed: SET DOWN and PUT AWAY in every view |
| Throwing one thing could smash a second pot; a customer could smash yours | Fixed |
| BUILD indoors drew furniture in one place and picked it up in another | Fixed |
| Third person lost you off the screen near a wall or the counter | Fixed: the camera backs out, the counter is cut away |
| Coming in from the patio put you mid-room; furniture could land on top of you | Fixed |
| A damaged date in a save crashed every launch; a failed backup import could wipe a profile | Fixed |
| Damaged guest record or furniture entry | Fixed |
| Sticker and naming screens: A did not match the outline, buttons unnamed, stickers cut off | Fixed |
| The long auction line ran off the screen; nothing said to look up at a shelf | Fixed |
| Wide furniture is narrower to bump into than it looks | Left as is, so rooms stay walkable |
| Very full rooms came close to the frame budget on the test machine | Open: needs a Steam Deck |
| With a mouse alone, a room view can only be left by keys or pad | Open |

## Stress tests before the next build, 31 December 2026

Three teams of AI agents. **No real controller, Steam Deck or Bluetooth hardware was used**, and none of these runs used the finished AppImages. Times are UTC and overlapped.

| Who | How long | What they did |
|---|---|---|
| Pottery tester | about 01:38 to 02:10 | Over 100,000 random inputs, repeated throwing and setting down, save and reload |
| Pottery finetuner | about 01:45 to 02:10 | 4,000 random leave and enter sequences, 400 cafe layouts |
| Pottery mini boss | about 12 minutes | 6 runs of 2,000 random steps: no pot lost or doubled |
| Scanner investigator | about 2 minutes | Read the code only |
| Virus hunt mini boss | two short checks | Game saves no research log; faults on the maintenance tool |
| Play tester | 01:37 to 01:52 | 25 feature scripts, 36 screens |
| Crash hunter | 01:39 to 02:11 | Random input with thousands of steps per seed, damaged save files, full and read-only disk, stopping the tool mid-play |
| Bugs team mini boss | about 7 minutes | Full and read-only disk, hundreds of random screen visits |

**Found and fixed:** a wrong shelf hint and a squeezed line in pottery; four ways a full, read-only or odd data folder crashed the game; a damaged log, a full disk or a second copy breaking Deckpass Maintenance; the tool forgetting a NO choice; on the Steam Deck, two pointers showing at once.

**Still open:** a second copy of the tool can still delete the log if NO is chosen there; in cramped cafe spots a third or fourth pot can share a spot; adding a profile on a full disk does nothing and says nothing.


### After the rebuild, same day

The new build was compared with the previous one, then a Steam Deck team (also AI agents, **no real Deck**) joined and everyone finetuned again. Times are UTC and approximate.

| Who | How long | What they did |
|---|---|---|
| Play tester | 02:59 to 03:05 | New against previous, game and maintenance tool |
| Crash hunter | 02:59 to 03:15 | Both builds, kill and reopen, resume |
| Pottery tester | 02:59 to 03:19, then 03:40 to 03:47 | Pottery on both, then the second rebuild: 1,500 carry steps, 55 restarts, over 10,000 random inputs |
| Steam Deck play tester | about 20 minutes, then 4 | About 23,500 random frames, then 36,500 on the second rebuild |
| Steam Deck button mapper | about 9 minutes | Every control on every screen, simulated |

**Found and fixed:** a trackpad press that could stick down; the trackpad staying dead after sleep; some PlayStation pads showing the wrong button names; a PATIO sign that read as "FATIO"; temporary files left after a failed save; the tool deleting logs without warning; wrong pottery hints and button map entries. At the author's request: no throwing by the pottery wheel or shelf, no undo on the stick click, and taking a pot in first person.

**The second rebuild passed** its retest by the play, pottery and Steam Deck testers. **Still open:** away from the wheel, D-pad left, left, A throws a held pot when rough play is on (the author's choice); where X takes a pot the hint can still say "PUNCH"; trackpad sleep and wake needs a real Deck.


### 31 December 2026: art, music and data files in the flagged game build

**Time:** 03:55 to 03:58 UTC.

**Why:** VirusTotal flags the game build as "Script/Wacatac", so we looked for anything hidden among its non-program
files, and for script files that ship.

**What was checked:** the game AppImage, unpacked, 1,859 files.

| Files | Count | How |
|---|---|---|
| PNG | 40 (our art) + icon | every chunk and checksum, nothing after the end; art is identical to the source repository |
| JPG | 16 | read to the end marker, nothing after it; identical to the repository |
| MP3 | 14 | walked frame by frame to the last byte, no tags; identical to the repository |
| OGG | 9 | every page and checksum, ends where the file ends; identical to the repository |
| Controller list | 1 | identical to the repository |
| Font, small bitmap (from pygame) | 2 | from the published pygame package; no hidden program or archive found |
| Compiled Python (.pyc) | 735 | every one matches the source file beside it |
| Python package files (pip) | 348 | match the checksums recorded at install |
| Python and system libraries | 597 | match their packages: 515 exactly, 82 differ only by the install folder written in and/or removed debug symbols |
| All files | 1,859 | searched for programs or archives inside other files, and for misnamed programs |

The 26 downloaded packages match the checksums in the package index saved at build time.

**Where the pictures and sounds come from:** the room art (PNG) from tools/paint_rooms.py, the views (JPG) from
tools/paint_vista.py, the nature sounds from tools/make_nature.py, the waterfall from tools/make_falls.py, the music
from assets/music/make_tracks.py (synthesised, no samples), the icon from app/build_appimage.sh. The controller list
comes from SDL_GameControllerDB.

**Script and text files that ship, other than .py:**
- AppRun (the start-up shell script, ours)
- python/ssl/misc/CA.pl and tsget.pl (OpenSSL's Perl helpers; the game never runs them)
- python/etc/conda/test-files/tk/0/hello.tcl (prints "Hello world!") and a CMakeLists.txt under test-files/zstd
  (leftovers from packaging; never run)
- Data or text only: gamecontrollerdb.txt, deckpass.desktop, .mambarc, RELEASE, licenses, package information,
  certificates and OpenSSL settings, C headers, .pxd and .pyi files, a saved copy of Python's build settings (.orig)
- No .bat, .ps1, .vbs, .js, .sh, .exe or .dll files.
- Also unneeded: four static libraries (libffi.a, libncurses++.a, libncurses++w.a, libbz2.a), used only for
  building software.

**What we found:** nothing hidden, altered or misnamed. The leftovers above break our own rule "ship no files the game
never runs"; removing them is ordinary tidying. Nothing shows that any of them causes the flag.

**Not checked:** no virus scanner was run here; the pictures and sounds were not remade from their scripts, only
compared with the repository; no search for data hidden in pixel or audio values; pip packages and the package index
were not downloaded again from the publishers; the AppImage launcher was not part of this pass.

**SHA-256**
- deckpass-art.zip: a53982db9fe7acc12354e93771ed40c622d3488957be9328f74e807ab2b27ba9
- deckpass-music.zip: bdb5a8adb9b0ac0122d771f97f731a6be1028a9f951370ad61a82c3ce7013880
- Game AppImage checked: 015ebeccef54115c846074ef4345bd7950e860b50c531f0933cec64a44096004

### 31 December 2026: the flag hunt and the tidied build

AI agents (Claude): two "bounty hunters", a play tester and a mini boss. About 03:55 to 04:20 UTC. No scanner was run by any of them.

- **History:** no change in the code explains the flag, and no suspect is proven. The most likely reading, still a guess, is a machine-learning judgement of the whole file.
- **Parts:** four unaltered bundles of the flagged game were prepared and checked, for the author to scan if the whole file is flagged again.
- **Tidy-up, agreed by the author:** 105 developer-only files are left out of the game (74 of them also from the tool), and the build is made in a neutral folder, so the builder's folder path is no longer written inside.
- **Retest of the tidied builds:** start, imports, sound, pictures, saving, pottery, shelves, kitchen, the passing helper against a pretend radio, the tray, and a recording with the tool all behaved as before. Not tried: a real Deck, controller or Bluetooth, two devices exchanging cards, other packages.

## 0.2.0 Windows files and Linux packages (31 December 2026)

Built by Claude from the release code (tag `v02.0`). Each was checked with the game's quick start-up test.

- **Windows, under Wine only:** setup installs, runs and uninstalls (saves kept); the portable opens in a window;
  the patio, carry, kitchen, pottery, station, two-fix, restore, chess, save and door tests showed no failures.
- **x86_64 packages:** the deb and the archive installed and started; the Fedora and Arch packages started from
  their unpacked files; the Flatpak started inside its sandbox. All with sound.
- **ARM packages, under emulation:** deb, Fedora and Arch started. No sound there, because the emulation lacked a
  system library (glib), so ARM sound is untested. The ARM AppImage file itself and the ARM archive were not run.
- **Not done:** real Windows, real ARM hardware, controllers, passing.

## Who was sent in, when and why

**How the teams fit together** (the setup from 31 December): findings and fixes travel down the tree to the author.

![Team role tree: four teams, each with testers and a finetuner, then a finetuner mini boss, the team mini bosses, Claude and the author](screens/tester-tree.png)

48 AI agents (Claude) were started between 29 and 31 December 2026, listed here by the job each was given. Not all were testers: some planned, built, fine-tuned or signed off. Times are UTC, taken from the session log when each was started; an agent brought back later is counted once. The log starts on 29 December, so agents before that are not listed. The Windows files and Linux packages for 0.2.0 were checked by the main assistant, with no extra agents.

### 29 December 2026: 12 agents

| Started | Who | Why |
|---|---|---|
| 01:30 | Controller sweep tester | The author wanted nothing conflicting on any control, and passing looked into without debug logs |
| 01:30 | Keyboard, mouse and trackpad tester | The author wanted nothing conflicting on any control, and passing looked into without debug logs |
| 01:30 | Gameplay crash hunter | The author wanted nothing conflicting on any control, and passing looked into without debug logs |
| 01:32 | Passing investigator | The author wanted nothing conflicting on any control, and passing looked into without debug logs |
| 02:24 | Controller mapping planner | One universal button layout |
| 02:49 | Pottery data and saves builder | Pottery, made for the author's mom |
| 02:49 | Pottery screens builder | Pottery, made for the author's mom |
| 02:53 | Pottery play tester, playing as mom | Pottery, made for the author's mom |
| 03:05 | Whole-game verifier | A last check that the whole game lined up and stayed light |
| 04:07 | Controls and free camera worker | The author kept pressing the wrong button by accident |
| 05:15 | Crowd and collision stress tester | A new cast of visitors could crowd the cafe |
| 05:15 | Visual checker | A new cast of visitors could crowd the cafe |

### 30 December 2026: 17 agents

| Started | Who | Why |
|---|---|---|
| 19:25 | Controller and input auditor | Fine-tuning after a build: controls first |
| 19:25 | Every-screen-by-controller tester | Fine-tuning after a build: controls first |
| 19:52 | Crash and data bug hunter | Crashes, bad saves and things that break the mood |
| 19:52 | Visual glitch hunter | Crashes, bad saves and things that break the mood |
| 20:09 | Pottery controller play tester | The author asked for a team on the pottery alone |
| 20:09 | Pottery finetuner | The author asked for a team on the pottery alone |
| 20:09 | Pottery button mapper | The author asked for a team on the pottery alone |
| 20:19 | Indoor cafe play tester | The author asked for boss agents over the whole game |
| 20:19 | Patio and extras play tester | The author asked for boss agents over the whole game |
| 20:19 | Universal button mapping verifier | The author asked for boss agents over the whole game |
| 20:19 | Boss finetuner | The author asked for boss agents over the whole game |
| 21:09 | Flag cleanup planner | The virus scanner flag |
| 21:09 | VirusTotal investigator | The virus scanner flag |
| 22:19 | Pottery play tester | Play testing the new build's features |
| 22:19 | Rooms and movement play tester | Play testing the new build's features |
| 22:19 | Profiles, parental controls and saves play tester | Play testing the new build's features |
| 22:19 | Controls play tester, on the built AppImage | Play testing the new build's features |

### 31 December 2026: 19 agents

| Started | Who | Why |
|---|---|---|
| 01:37 | Virus hunt scanner investigator | Teams formed to test the game and Deckpass Maintenance as separate builds |
| 01:37 | Bugs team play tester | Teams formed to test the game and Deckpass Maintenance as separate builds |
| 01:37 | Pottery team tester | Teams formed to test the game and Deckpass Maintenance as separate builds |
| 01:37 | Bugs team crash hunter | Teams formed to test the game and Deckpass Maintenance as separate builds |
| 01:40 | Virus hunt mini boss | Teams formed to test the game and Deckpass Maintenance as separate builds |
| 01:45 | Pottery team finetuner | The author added a finetuner to each team |
| 01:45 | Virus hunt finetuner | The author added a finetuner to each team |
| 01:45 | Bugs and crashes finetuner | The author added a finetuner to each team |
| 02:11 | Finetuner mini boss | One finetuner over all three teams |
| 02:37 | Pottery mini boss | Sign-off before the new build |
| 02:37 | Bugs and crashes mini boss | Sign-off before the new build |
| 02:59 | Steam Deck play tester | A Steam Deck team, after a second pointer showed up on the author's Deck |
| 02:59 | Steam Deck button mapper | A Steam Deck team, after a second pointer showed up on the author's Deck |
| 03:19 | Steam Deck finetuner | A Steam Deck team, after a second pointer showed up on the author's Deck |
| 03:30 | Steam Deck mini boss | A Steam Deck team, after a second pointer showed up on the author's Deck |
| 04:03 | Bounty hunter, parts | The flag was still on the game: the bounty hunt |
| 04:03 | Bounty hunter, history | The flag was still on the game: the bounty hunt |
| 04:03 | Flag hunt play tester | The flag was still on the game: the bounty hunt |
| 04:12 | Flag hunt mini boss | The flag was still on the game: the bounty hunt |
