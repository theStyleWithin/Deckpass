"""The choices that make up a little figure, as plain numbers, and what each costs.

Kept apart from the drawing so the passing helper can read and check them without it.
"""
_COLOURS = ("TEAL", "BRICK", "DENIM", "MUSTARD", "MOSS", "PLUM", "SLATE", "CREAM", "BLACK", "SNOW", "SCARLET",
            "TANGERINE", "SUNSHINE", "LIME", "FOREST", "MINT", "SKY", "NAVY", "INDIGO", "LILAC", "MAGENTA",
            "BLUSH", "COCOA", "GOLD")

# key: (title, price of each paid choice, how many of the first ones are free, names)
PARTS = {
    "skin": ("SKIN", 0, 10, ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10")),     # never for sale
    "hair": ("HAIR", 60, 6, ("SHORT", "LONG", "BUN", "SPIKY", "CURLY", "BOB", "PONYTAIL", "TWIN TAILS", "AFRO",
                             "MOHAWK", "BUZZ", "BALD", "SIDE SWEEP", "BRAIDS", "SPACE BUNS", "FLOWING",
                             "UNDERCUT", "POMPADOUR", "BOWL CUT", "PRINCESS")),
    "colour": ("HAIR COLOUR", 40, 8, ("INK", "CHESTNUT", "AUBURN", "BLONDE", "SILVER", "BLUE", "ROSE", "JADE",
                                      "SNOW", "JET", "HONEY", "CHERRY", "TANGERINE", "LIME", "AQUA", "ROYAL",
                                      "LAVENDER", "BUBBLEGUM", "CRIMSON", "ICE")),
    "eyes": ("EYES", 30, 4, ("BLUE", "BROWN", "GREEN", "VIOLET", "HAZEL", "GREY", "AMBER", "RUBY", "AQUA",
                             "PINK", "GOLD", "MIDNIGHT")),
    "ears": ("EARS", 100, 1, ("NONE", "BUNNY", "FOX", "BEAR", "PUPPY", "ELF", "ANTENNAE")),
    "outfit": ("OUTFIT", 80, 1, ("PLAIN", "STRIPES", "HOODIE", "SUIT", "DRESS", "OVERALLS", "SWEATER", "SCARF",
                                 "VEST", "JERSEY", "DOTS", "KIMONO",
                                 "SNOWFLAKE", "BLOSSOM", "HAWAIIAN", "FLANNEL")),      # one for each season
    "top": ("TOP COLOUR", 30, 8, _COLOURS),
    "legs": ("LEGS", 30, 8, _COLOURS),
    "shoes": ("SHOES", 30, 1, ("BROWN", "BLACK", "WHITE", "RED", "BLUE", "PINK", "GOLD", "GREEN", "PURPLE",
                               "ORANGE", "SILVER", "MINT")),
    "hat": ("HEADWEAR", 50, 5, ("NONE", "BEANIE", "CAP", "PHONES", "BOW", "TOP HAT", "CROWN", "WIZARD",
                                "HEADBAND", "FLOWER", "HALO", "HORNS", "CHEF", "PIRATE", "SANTA", "BERET",
                                "COWBOY", "PARTY", "HARD HAT", "SPROUT", "FROG HOOD", "NINJA BAND", "TIARA",
                                "STRAW HAT", "VIKING", "BOBBLE HAT", "EARMUFFS", "REINDEER", "FLOWER CROWN", "RAIN HAT",
                                "SNORKEL", "SUN HAT", "PUMPKIN", "WITCH", "LEAF CLIP")),
    "glasses": ("GLASSES", 40, 1, ("NONE", "ROUND", "SQUARE", "SHADES", "HEARTS", "STARS", "MONOCLE",
                                   "EYEPATCH", "VISOR", "GOGGLES")),
    "back": ("ON YOUR BACK", 150, 1, ("NONE", "BACKPACK", "CAPE", "ANGEL WINGS", "BAT WINGS", "FAIRY WINGS",
                                      "BALLOON", "GUITAR", "SWORD", "JETPACK", "BUTTERFLY")),
    "frame": ("PICTURE FRAME", 70, 1, ("NONE", "OAK", "SILVER", "GOLD", "ROSE", "TEAL", "NEON", "HEARTS",
                                       "STARS", "VINES", "CHECKER", "RAINBOW", "FILM", "CLOUDS", "FLAMES",
                                       "PEARLS")),
}
# in the order the first-time maker offers them: (key, title, how many). The rest are optional in a look.
BASIC = ("skin", "hair", "colour", "eyes", "top", "legs", "hat")
CHOICES = tuple((key, PARTS[key][0], len(PARTS[key][3])) for key in BASIC + tuple(k for k in PARTS if k not in BASIC))


def tag(key, value):
    return f"look:{key}:{value}"


def price(key, value):
    _, cost, free, _ = PARTS[key]
    return 0 if value < free else cost


def has(owned, key, value):
    return not price(key, value) or tag(key, value) in owned


def clean(value):
    """A complete look, or None. Only small whole numbers get through."""
    if not isinstance(value, dict):
        return None
    look = {}
    for key, _, count in CHOICES:
        v = value.get(key) if key in BASIC else value.get(key, 0)
        if type(v) is not int or not 0 <= v < count:
            return None
        look[key] = v
    return look
