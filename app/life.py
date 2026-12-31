"""What the little people do with themselves: moods, chats, naps and errands.

Everything follows from who someone is and the clock, so nothing is saved and no screen has
to remember it. Every line they say is written here: nothing a stranger wrote is ever in a
speech bubble. No drawing in this file.
"""
import random

FPS = 30
SLOT = 6 * FPS                  # each person picks something new this often

OWN = {}                        # someone with lines of their own
NATURES = {
    "CHATTY": (["HI THERE!", "GUESS WHAT?", "SO ANYWAY...", "NICE HAT!"], ["heart", "note", "dots"]),
    "SLEEPY": (["SO COMFY...", "YAWN...", "FIVE MORE MINUTES", "WARM IN HERE"], ["zzz", "zzz", "dots"]),
    "MUSICAL": (["LA LA LA", "I LOVE THIS SONG", "HMM HMM HMM", "ENCORE!"], ["note", "note", "heart"]),
    "CURIOUS": (["WHAT'S THAT?", "OH! A NEW CHAIR?", "I WONDER...", "WHO'S THAT?"], ["ask", "bang", "spark"]),
    "FOODIE": (["SMELLS GOOD!", "ONE MORE SLICE?", "BEST COCOA EVER", "YUM!"], ["heart", "spark", "dots"]),
    "PLAYER": (["ONE MORE RUN!", "SO CLOSE!", "NEW RECORD!", "SAVE FIRST..."], ["bang", "spark", "sweat"]),
}
MOODS = {"heart": "happy", "note": "happy", "spark": "wow", "bang": "wow", "ask": "", "zzz": "closed",
         "dots": "", "sweat": "closed"}


def nature(person):
    return random.Random(f"nature {person}").choice(sorted(NATURES))


def _moment(person, tick):
    """(which slot, how far into it): everyone's slots start at a different time."""
    offset = random.Random(f"offset {person}").randrange(SLOT)
    return divmod(tick + offset, SLOT)


def doing(person, tick, bring=""):
    """{"pose": figure options, "lift": pixels up, "emote": icon or None, "say": words or None}"""
    slot, into = _moment(person, tick)
    rng = random.Random(f"{person} {slot}")
    lines, emotes = OWN.get(person) or NATURES[nature(person)]
    out = {"pose": {}, "lift": 0, "emote": None, "say": None}
    pick = rng.random()
    active = into < SLOT * 2 // 3
    if pick < .20 and active:
        out["emote"] = rng.choice(emotes)
        out["pose"]["mood"] = MOODS[out["emote"]]
        if out["pose"]["mood"] == "happy":
            out["lift"] = (0, 2, 4, 2)[into // 4 % 4]                 # a little hop
    elif pick < .32 and into < SLOT // 2:
        extra = [f"I BROUGHT {bring}!"] if bring else []
        out["say"] = rng.choice(lines + extra)
        out["pose"]["mood"] = "talk" if into // 5 % 2 else ""
    elif pick < .44 and into < FPS * 2:
        out["pose"]["arm"] = 1                                      # a sip, or a stretch
        out["pose"]["mood"] = "closed"
    elif (tick + slot * 17) % (FPS * 4) < 4:
        out["pose"]["mood"] = "closed"                              # a blink
    if (tick // (FPS * 2) + len(person) + slot) % 2 and not out["lift"]:
        out["lift"] = 1                                             # breathing
    return out


def chat(left, right, table, tick):
    """Two people at one table sometimes talk: (who speaks, words, what the other shows), or None."""
    slot, into = divmod(tick + table * 37, SLOT * 2)
    rng = random.Random(f"chat {left} {right} {slot}")
    if rng.random() >= .2 or into >= SLOT:
        return None
    first = into < SLOT // 2
    speaker = left if first else right
    words = rng.choice(["DID YOU SEE THAT?", "WHAT ARE YOU PLAYING?", "COME HERE OFTEN?", "TRY THE CAKE!"]
                       if first else ["NO WAY!", "A COZY ONE", "EVERY DAY NOW", "OH, YES!"])
    return speaker, words, "bang" if first else "heart"
