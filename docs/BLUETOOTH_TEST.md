# Bluetooth passing test plan

A small throwaway program to find out whether passing works, before the app is built. **No test has been run yet.**

## Requirements

- Works without root
- First-time setup is easy enough for anyone: no terminal and no technical steps
- Passing always works in Game Mode and while a game is being played

## What you need

- A Steam Deck
- A second device: another Deck, or a Linux computer with Bluetooth LE

## The test program

- A background helper that runs as your user, without root
- It advertises a Deckpass service over Bluetooth LE and looks for the same service
- It sends a made-up card with a small test picture, in pieces, and checks that it arrives intact
- It writes a log with times, results and signal strength. It records only devices running the test, and no names or game titles
- One step to start it and one to stop and remove it, set up once in Desktop Mode
- No internet connection while it runs

## Tests

Run them in order. Stop and rethink if 1 or 2 fails.

| # | Question | How | Pass |
|---|---|---|---|
| 1 | Do two devices find each other? | Both on, side by side, Desktop Mode | Both log the other within 1 minute, without root |
| 2 | Does a card with a picture arrive? | Same | Both receive it intact |
| 2b | Are blocked people left out? | Block one device from the other | No card passes in either direction |
| 3 | Does it work in Game Mode? | Switch to Game Mode, no game open | Same as 2 |
| 4 | Does it work while playing? | Run a game | Same as 2, with no noticeable slowdown |
| 5 | Does it disturb other Bluetooth gear? | Play with a Bluetooth controller or headphones | No new dropouts or lag |
| 6 | What does sleep do? | Sleep a Deck, then wake it | Record what happens; passing resumes by itself after waking |
| 7 | How long must people be in range? | Walk past at normal speed, then stop for a moment | Record the shortest time that works |
| 8 | How far does it reach? | Same room, then further apart | Record the distance |
| 9 | What does it cost the battery? | One hour with it, one hour without | Record the difference |

## If something fails

- **Cannot work without root:** this misses a requirement; stop and look for another way before deciding anything
- **Fails in Game Mode or while playing:** try another way of running the helper, such as a Decky Loader plugin
- **Picture too slow:** send the card first and a smaller picture after, or finish it on the next meeting
- **Disturbs controllers or headphones:** scan less often, or pause passing while they are connected
