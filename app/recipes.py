"""Recipe swap and the cafe passport: what visitors bring, and what you have done.

Every cafe is handed one ingredient a week, and its card carries it. Welcoming
someone adds theirs to your pantry. Nothing is used up or expires, and nothing
about your pantry or stamps is ever sent to anyone.
"""
import hashlib
import time

INGREDIENTS = ("CINNAMON", "COCOA", "VANILLA", "HONEY", "BERRY", "MINT")
RECIPES = (("Boss Rush Espresso", ("COCOA", "CINNAMON")), ("Save Point Latte", ("VANILLA", "HONEY")),
           ("Side Quest Scone", ("BERRY", "HONEY")), ("Respawn Mint Tea", ("MINT", "HONEY")),
           ("Loot Drop Brownie", ("COCOA", "BERRY", "VANILLA")), ("Final Level Cake", INGREDIENTS))
NAMES = tuple(name for name, _ in RECIPES)
HANDHELDS = ("ROG Ally", "Legion Go", "AYN Thor")
# id, and the two lines printed on the stamp
STAMPS = (("visitor", "FIRST", "VISITOR"), ("regular", "FIRST", "REGULAR"), ("p10", "10", "PEOPLE"),
          ("p25", "25", "PEOPLE"), ("p100", "100", "PEOPLE"), ("deck", "A STEAM", "DECK"),
          ("pc", "A PC", "GAMER"), ("handheld", "ANOTHER", "HANDHELD"), ("recipe", "FIRST", "RECIPE"),
          ("menu", "FULL", "MENU"), ("five", "5-VISIT", "REGULAR"), ("day", "5 IN", "A DAY"))


def mine(card_id, now=None):
    """This week's ingredient for a cafe."""
    week = time.strftime("%G-%V", time.localtime(now))
    return INGREDIENTS[hashlib.sha256(f"{card_id} {week}".encode()).digest()[0] % len(INGREDIENTS)]


def unlocked(pantry, own):
    """Dishes you can make. Your own ingredient helps, but a visitor must bring at least one."""
    return [name for name, need in RECIPES
            if set(need) <= set(pantry) | {own} and set(need) & set(pantry)]


def earned(welcomed, dishes):
    """Stamps deserved right now. welcomed is the guests you have let in."""
    devices = {g.get("device") for g in welcomed}
    days = [g.get("last_day") for g in welcomed]
    checks = {"visitor": bool(welcomed), "regular": any(g["count"] >= 2 for g in welcomed),
              "p10": len(welcomed) >= 10, "p25": len(welcomed) >= 25, "p100": len(welcomed) >= 100,
              "deck": "Steam Deck" in devices, "pc": "PC" in devices,
              "handheld": bool(devices & set(HANDHELDS)), "recipe": bool(dishes),
              "menu": len(dishes) == len(RECIPES), "five": any(g["count"] >= 5 for g in welcomed),
              "day": any(days.count(d) >= 5 for d in set(days) if d)}
    return [key for key, _, _ in STAMPS if checks[key]]
