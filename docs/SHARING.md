# What Deckpass shares over Bluetooth

These rules are permanent. No update, plugin or new feature may move anything out of **Never shared**.
Anything new starts in **Never shared** until the project owner decides otherwise.

Treat your card as **public to people nearby**: it is signed so it cannot be faked, but it is not
encrypted.

## Always on your card (while passing is on)

- The name you chose (a nickname is best, not your real name)
- Your card picture: a built-in one, or your own
- Your avatar's look
- A random Deckpass ID and public key, so the same player is recognized again
- One recipe ingredient you bring along

## Optional: your choice

- Your status message (leave it empty to share none)
- Games: only the ones you tick (last played, up to 3 favorites, up to 3 most played). Games are private until you do
- Your device type, such as Steam Deck (can be switched off)
- Your operating system name (can be switched off)
- Your cafe layout: furniture, styles and coffee counter, and your porch's furniture and looks, only. Off until you turn it on, and **never** sent from a child's profile
- Your newest three pots (shape and paint only, no names or dates). Off until you turn it on, and **never** sent from a child's profile
- Your cafe record: five totals (achievements unlocked, glass broken, chess games, chess wins, porch visits),
  with no dates, times or names. Off until you turn it on, and **never** sent from a child's profile
- Passing itself: always, only during hours you pick, or off

## Never shared: too personal

- Your calendar: plans, notes, dates, times and reminders (**hard rule**)
- Your game diary, the game marked on each calendar day (**hard rule**)
- Your game journal: notes, game tags and screenshots (**hard rule**)
- Play time records, and your activity page beyond the five totals of an optional cafe record
- PINs, parental controls and family profiles
- Your block list and blocked games
- Who you have passed, and their cards
- Games you have not ticked
- Coins, purchases, which achievements you have, mods and plugins
- Your private key
- Real names, email, accounts, passwords, location, and files on your computer

## Good to know

- Nearby devices can tell that a Deckpass is around.
- Your computer's own Bluetooth name is handled by your system, not by Deckpass, and others may see it.
  Do not put your real name in it.
- A backup you export holds your calendar, journal and saves. It is a file you move yourself; Deckpass never sends it.
- Deckpass has no server and no developer dashboard.

To check the rules against the code, run `python3 tools/check_sharing.py` (needs Deckpass's Python packages).
