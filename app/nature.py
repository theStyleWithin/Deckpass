"""Which sounds of nature suit the patio at this hour and season, and how loud each is."""


def mix(phase, season):
    """{name of a nature_*.ogg: volume}. The rain matches what you see falling."""
    if season == "winter":
        out = {"wind": .8, "ice": .7}
        if phase == "night":
            out["owl"] = .5
        elif phase != "sunset":
            out["birds"] = .2
        return out
    if phase == "night":
        out = {"spring": {"frogs": .7, "rain": .5}, "summer": {"crickets": .8, "owl": .45, "frogs": .25},
               "autumn": {"crickets": .45, "owl": .6, "rain": .6}}.get(season, {"rain": .6})
    elif phase == "sunset":
        out = {"spring": {"frogs": .5, "birds": .35}, "summer": {"crickets": .6, "birds": .3, "cicadas": .25},
               "autumn": {"crickets": .5, "wind": .3, "rain": .5}}.get(season, {"rain": .6})
    else:
        out = {"spring": {"birds": .8 if phase == "day" else 1.0},
               "summer": {"birds": .6, "cicadas": .5} if phase == "day" else {"birds": 1.0, "crickets": .2},
               "autumn": {"birds": .3, "wind": .35, "rain": .55}}.get(season, {"rain": .6})
    return out
