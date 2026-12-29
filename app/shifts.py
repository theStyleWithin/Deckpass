"""Two doormen share the day: one has 2 in the morning to 2 in the afternoon, the other the rest.

If you are in the game as the clock reaches 2 in the afternoon, the relief walks in, they have a
word, and the one going off leaves to wait out on the patio. Come later and you have missed it; the
swap in the middle of the night happens quietly.
"""
import clock

DAY = (2, 14)                   # the first one's shift: from, to
LATE = 5                        # minutes past the hour the handover can still begin (a PC waking up)
WALK, TALK, LAUGH = 90, 130, 60             # frames
LINES = ("ALRIGHT BUDDY, I'M HERE TO TAKE OVER THE REST OF YOUR SHIFT.",
         "THANK GOD, I FINALLY GET A BREAK. THEY DON'T PAY ME ENOUGH TO BE FRIENDLY.",
         "HA HA HA!")
# when each part of the handover ends
ARRIVED = WALK
ASKED = ARRIVED + TALK
ANSWERED = ASKED + TALK + 40
LAUGHED = ANSWERED + LAUGH
OVER = LAUGHED + WALK


def due(hour=None):
    """Whose shift it is by the clock: 0 by day, 1 by night."""
    hour = clock.now().tm_hour if hour is None else hour
    return 0 if DAY[0] <= hour < DAY[1] else 1


class Shifts:
    def __init__(self):
        self.on = due()         # who is at the door
        self.at = None          # frames into a handover, or None

    def step(self):
        if self.at is None:
            if due() != self.on:
                now = clock.now()
                if now.tm_hour == DAY[1] and now.tm_min < LATE:
                    self.at = 0
                else:
                    self.on = due()         # you were not there for it
            return
        self.at += 1
        if self.at >= OVER:
            self.on, self.at = 1 - self.on, None

    def resting(self):
        """Who is out on the patio, or None while both are indoors."""
        return 1 - self.on if self.at is None else None

    def says(self):
        """(who speaks: "relief" or "tired", words) right now, or None."""
        if self.at is None or not ARRIVED <= self.at < LAUGHED:
            return None
        if self.at < ASKED:
            return "relief", LINES[0]
        if self.at < ANSWERED:
            return "tired", LINES[1]
        return "relief", LINES[2]

    def where(self, post, door):
        """{"tired": (x, z, walking), "relief": (x, z, walking)} between the post and the door."""
        t = self.at
        beside = post[0] + 44, post[1] + 6
        between = lambda a, b, k: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        if t < ARRIVED:
            return {"tired": (*post, False), "relief": (*between(door, beside, t / WALK), True)}
        if t < LAUGHED:
            return {"tired": (*post, False), "relief": (*beside, False)}
        k = (t - LAUGHED) / WALK
        return {"tired": (*between((post[0] - 4, post[1] + 26), door, k), True),
                "relief": (*between(beside, post, min(1.0, k * 2)), k < .5)}
