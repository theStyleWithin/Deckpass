"""The chandelier's dimmer: five steps from full light down to the table candles alone."""

NAMES = ("FULL", "SOFT", "LOW", "DUSK", "CANDLES")
ROOM = (1.0, .76, .55, .38, .22)        # how much of the room's light is left
LAMP = (1.0, .66, .38, .17, 0.0)        # and of the chandelier's and the other lamps'
CANDLE = (0.0, .25, .5, .75, 1.0)       # how much the candles are left to carry it


def level(data):
    n = data.get("dim", 0)
    return n if type(n) is int and 0 <= n < len(NAMES) else 0


def tint(n):
    """What to multiply the picture by: it warms a little as it darkens."""
    f = ROOM[n]
    return int(255 * f), int(255 * f * (.92 + .08 * f)), int(255 * min(1.0, f * .94 + .05))
