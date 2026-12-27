# Bluetooth passing test

Throwaway program for [the test plan](../../docs/BLUETOOTH_TEST.md). It is not the app. It sends a random test ID and random bytes standing in for a picture: no names, pictures or games.

Copy this folder to both devices (on the Deck, in Desktop Mode). Open a terminal in the folder on each and run:

```bash
bash run.sh start
```

The first start downloads one Python package, so it needs internet once. Wait a minute with both devices close, then on each:

```bash
bash run.sh log
```

A line starting with `PASS` means a card arrived intact.

Then switch the Deck to Game Mode, play something for a few minutes, come back to Desktop Mode and read the log again. Times in the log show what passed while you played.

To try blocking, take the other device's ID from the log, run this, wait two minutes and read both logs:

```bash
bash run.sh block PEER_ID
```

When finished, on both devices:

```bash
bash run.sh remove
```

It runs until you stop or remove it, including after a restart. `remove` deletes the log, so copy what you want first.
