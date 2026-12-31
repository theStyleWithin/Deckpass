# Virus scanner results, and how to keep Deckpass clean

Kept so that DEBUG mode and passing can keep improving without repeating this work.

## Our intent

We are not trying to disguise anything. That would not be ethical. We want Deckpass to be safe and feasible
without destroying the utility we need for its vision, reviving StreetPass, to see itself fulfilled. Every
result is written down here, flags included, and the source is public.

## What happened (VirusTotal, December 2026)

| File (start of SHA-256) | What changed since the row above | Result |
|---|---|---|
| AppImage `ad59bfaf` | Bluetooth recovery; DEBUG read the system's Bluetooth log | 1/65: Microsoft `Trojan:Script/Wacatac.B!ml` |
| AppImage `70251116` | Removed Python's unused Windows/macOS scripts and Tcl leftovers | 1/65: Microsoft, same |
| Launcher alone `617aa773` | The AppImage project's `continuous` launcher, unchanged from its download | 1/65: TrendMicro-HouseCall `Trojan.Linux.Gen` |
| Launcher alone `2fca8b44` | Its dated release `20251108` | 0/64 |
| AppImage `d5bc67e8` | Pinned that launcher, with a checksum | 1/65: Microsoft |
| AppImage `e1a9c49c` | DEBUG slimmed: no system log, no other program | 1/60: Microsoft |
| AppImage `96a0a7e7` | DEBUG switches itself off after 10 minutes | **0/64** |
| AppImage `370b5f4e` | Cafe features only: constellations, passport stamps, decorating, the cast's reactions | **Clean** (reported by the tester; count not noted) |
| AppImage `82234a41` | Cafe features only: the sticker passport, layer order behind the counter | **0/58** |
| AppImage `03f1d288` | Controller mapping (adds SDL's controller list, a text file), playtest fixes, safer saving | 1/64: Microsoft `Trojan:Script/Wacatac.B!ml` |
| AppImage `6e93f0be` | Cafe features only: solid furniture, pot shelves, album, names, stars, stickers (31 December) | 1/60: Microsoft `Trojan:Script/Wacatac.C!ml` |

## The final build (`03f1d288`)

One scanner of 64 flagged it, with a machine-learning guess. Compared with the last clean build (`82234a41`),
the code added runs no other program, opens no connection and builds no code. The new things that ship are the
controller list and game code. **We think it is a false positive, but we have not proved it**, and the cause is
not known. The flag is Microsoft's, the same one earlier builds drew.

We then scanned that build in parts. All came back clean:

| Part (start of SHA-256) | Result |
|---|---|
| The controller list alone `ac9ad9ee` | **0/61** |
| The game code `4e0d3655` | **0/63** |
| Python, its libraries and the start-up file `4231e9f3` | **0/57** |
| The launcher alone `2fca8b44` (scanned earlier) | 0/64 |

So the flag did not follow any part that holds code. The art and music were not scanned on their own. A guess
made from the whole file is the likeliest explanation, though still not proof. **We are keeping this build
and treating the flag as a false positive.** It has not been reported to Microsoft. Game files were also checked
against the source (all 172 match) and library files against their published checksums (the only ones that
differ have the install folder written into them).

## Side experiment: the game and DEBUG as two programs

**The project author's solution**, proposed on 31 December 2026 while testing and investigating the triggers: build
two AppImages, each with one job.

- **Deckpass**, the game, with DEBUG mode's recording taken out.
- **Deckpass Maintenance**, a separate tool for testing and research on passing. You run it beside the game, and it
  records what passing does while you play.

The question: does the game scan clean without DEBUG in it, and does the flag follow the tool? DEBUG has **not**
been shown to be the cause, so this may well not clear it. Either answer narrows the search. Nothing is disguised:
both programs are built from the source in this repository, and the game keeps one small, plain hook that tells the
tool each step of a meeting and any crash, only while the tool is running. The radio report, the counting and the
state watching are done by the tool itself, and the game saves no record.

| File (start of SHA-256) | Result |
|---|---|
| Game without DEBUG `5e49aa54` | Not scanned yet |
| Maintenance tool `95a1b48b` | Not scanned yet |
| Game after the team fixes `7ef3a048` | Not scanned yet |
| Maintenance tool after the team fixes `278454d8` | Not scanned yet |
| Game after the Steam Deck finetuning `015ebecc` | 1/65: Microsoft `Trojan:Script/Wacatac.B!ml` |
| Maintenance tool after the Steam Deck finetuning `f67112ab` | **0/65** |

**First answer (31 December, scanned by the author):** the flag did not follow the tool. The research tool is
clean and the game is still flagged without DEBUG's recording in it. So that recording code is not needed for the
game to draw the flag. It does not say what is: the two files differ in much more than DEBUG (the game is three
times the size and carries the passing helper, its libraries, the game code and the assets). The other rows were
not scanned. **The author is keeping the two programs apart**, because it may help get to the bottom of this.

**The art and music on their own** (from the flagged game `015ebecc`, packed as shipped, scanned by the author):

| Part (start of SHA-256) | Result |
|---|---|
| Art `a53982db` | **0/63** |
| Music and nature sounds `bdb5a8ad` | **0/65** |

Neither draws the flag by itself. A scan of a part does not prove how the scanner judges the whole file.

**Tidied build** (31 December): 105 files only a developer or compiler reads are left out, following rule 7, and
the build is made in a neutral folder. This is housekeeping, not a change aimed at the scanner.

| File (start of SHA-256) | Result |
|---|---|
| Game, tidied `62caf823` | **0/65** |
| Maintenance tool, tidied `fe366263` | 1/65: Microsoft `Trojan:Script/Wacatac.C!ml` |

**The flag moved.** The same tidy-up went into both. The game went from flagged to clean, and the tool, clean just
before (`f67112ab`, 0/65), is now flagged, with no change to its code. That points to the scanner's guess changing
with small changes to a file, not to something either program does. It is still not proof.

**The game build for release is `62caf823`. Do not rebuild it** (the author's decision): a rebuild is a new file
with its own result. It was built from the source at commit `3bf6cd6`; the version written inside it names the
commit before, which lacks only the build-script tidy-up. Work on the tool goes on separately.

## What it shows

- The launcher's own flag went away with the pinned release. That one has a clear cause and fix.
- **No change is known to have cleared Microsoft's flag.** The last step only added a timer. `!ml` means a
  machine-learning guess, and a rebuild can land on either side of it. It can come back.
- Slimming DEBUG did not clear it by itself, so DEBUG was not shown to be the cause.
- No virus was found by looking: the game files matched the source, and 348 library files matched their
  published checksums. That is not a full malware analysis.
- A clean scan is true for that exact file on that day only.

## Rules when changing DEBUG or passing

These keep the program doing as little as possible, which is good in itself and gives scanners less to guess at.

1. DEBUG stays off until the player switches it on, and switches itself off after 10 minutes.
2. It writes only what finding the bug needs, and only when something changes.
3. It reads no system logs and runs no other program. If a system log is needed, ask the tester to run the
   command and send the output.
4. It sends nothing. The tester attaches the file.
5. Device type and system stay optional.
6. Add no new program calls, shell scripts, downloads or root requests without saying why in the pull request.
   (Passing's "turn Bluetooth on for me" already asks for a password; keep it the only one.)
7. Ship no files the game never runs. Keep the launcher pinned and checked (`app/build_appimage.sh`).
8. Never hide or disguise anything to get past a scanner: no packing, scrambling or padding, and no rebuilding
   over and over just to roll a new result. That is what malware does, and it would cost players' trust.

## Before sharing a build

1. Note its checksum: `sha256sum Deckpass-x86_64.AppImage`
2. Upload that exact file to VirusTotal and add a row above.
3. **Clean:** share it.
4. **One `!ml` or generic flag:** compare with the last clean build (`git log`, `git diff`). If nothing new
   does anything risky, treat it as a likely false positive and say so plainly beside the download.
5. **Two or more scanners, or a named malware family:** do not share it. Scan the parts (game, Python,
   launcher) separately and find the cause first.
6. A new launcher release: scan the launcher alone, then update the version and checksum in the build script.

Windows 0.2.0, built from the release code and scanned by the author on 31 December 2026:

| File (start of SHA-256) | Result |
|---|---|
| `Deckpass-Windows-Installer.zip` `d5baaa34` (holds setup exe `a3c5e70b`) | 0/66 |
| `Deckpass-Windows-Portable.zip` `13f51382` (holds portable exe `21e9cdab`) | 0/64 |

These are the zips' scores; the exe files inside have not been scanned on their own.

Linux 0.2.0 files beyond the x86_64 AppImage, scanned by the author as each came in (31 December 2026):

| File (start of SHA-256) | Result |
|---|---|
| `Deckpass-aarch64.appimage` `947437cf` | 0/65 |
| `Deckpass-AnyLinux-ARM.zip` `da7ace45` | 0/59 |
| `Deckpass-AnyLinux-x86_64.zip` `f0160e2d` | 0/65 |
| `Deckpass-Arch-ARM.zip` `cae42450` | 0/64 |
| `Deckpass-Arch-x86_64.zip` `8ddaa95f` | 0/45 (fewer scanners answered; Microsoft among them) |
| `Deckpass-AUR-handoff.zip` `5ff37ed3` | 0/63 |
| `Deckpass-Debian-Ubuntu-ARM.zip` `a6e2b23b` | 0/64 |
| `Deckpass-Debian-Ubuntu-x86_64.zip` `a729b1e3` | 0/64 |
| `Deckpass-Fedora-openSUSE-ARM.zip` `0f192751` | 0/63 |
| `Deckpass-Fedora-openSUSE-x86_64.zip` `30d59b68` | 0/63 |
| `Deckpass-Flathub-handoff.zip` `dc02c791` | 0/66 |
| `Deckpass-Flatpak-x86_64.zip` `2549f2c6` | 0/65 |

All twelve came back clean. A zip's score is not the score of the files inside it, and a scan is true for its day only.
