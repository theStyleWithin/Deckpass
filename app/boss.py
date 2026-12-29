"""The three who work here know whose cafe it is, and say so by the computer's clock."""
import clock

WHO = ("waitress", "barista", "doorman")     # who speaks, in turn
BEAT, TURN = 30, 90                          # frames before the first, and for each

LINES = {   # part of the day: what each of them says as you open the cafe
    "morning": ("GOOD MORNING, BOSS!", "MORNING, BOSS. COFFEE'S ON.", "MORNING, BOSS. ALL CLEAR."),
    "afternoon": ("GOOD AFTERNOON, BOSS!", "AFTERNOON, BOSS. STILL HERE.", "AFTERNOON, BOSS."),
    "evening": ("GOOD EVENING, BOSS!", "EVENING, BOSS. NO OVERTIME?", "EVENING, BOSS. ALL QUIET."),
    "night": ("UP LATE, BOSS? WELCOME!", "IT'S LATE, BOSS. REALLY?", "BOSS. I'VE GOT THE DOOR."),
}
BACK = ("WELCOME BACK, BOSS!", "OH. YOU'RE BACK, BOSS.", "WELCOME BACK, BOSS.")


def part(hour=None):
    hour = clock.game().tm_hour if hour is None else hour
    return "morning" if 5 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening" if 17 <= hour < 22 else "night"


class Hail:
    """One round of greetings at a time: on opening, on coming back, and as the day moves on."""

    def __init__(self):
        self.due, self.started, self.lines, self.part = None, 0, (), part()

    def expect(self, back=False):
        self.due = "back" if back else "hello"

    def update(self, tick, watching):
        """watching: the player is looking at the cafe itself, so they would hear it."""
        now = part()
        if now != self.part:
            self.part, self.due = now, "hello"
        if self.due and watching:
            self.lines = BACK if self.due == "back" else LINES[now]
            self.started, self.due = tick, None

    def saying(self, tick):
        """(who, words) at this moment, or None."""
        turn, into = divmod(tick - self.started - BEAT, TURN)
        if self.lines and 0 <= turn < len(WHO) and into < TURN - 8:      # a breath between them
            return WHO[turn], self.lines[turn]
        return None
