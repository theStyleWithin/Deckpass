"""The cafe's books. All play money: there is no real money anywhere in Deckpass.

What visitors spend is the cafe's takings. Once a week the three who work here are paid, and then
you take your salary: half of what the week's takings left after wages. It goes in your own wallet,
apart from the cafe's money, to treat yourself with as a customer. The rest stays for decorating.
"""
import time

import clock

STAFF = ("BARISTA", "WAITRESS", "DOORMAN", "PASTRY CHEF")
WAGE = 100                  # coins each, a week
SHARE = 2                   # your salary is one part in this many of the profit
PRICES = {"COCOA": 5, "COFFEE": 4, "LATTE": 6, "MINT TEA": 4, "CAKE": 7, "SCONE": 5, "BROWNIE": 6, "COOKIE": 3, "SANDWICH": 8}


def week(now=None):
    return time.strftime("%G-W%V", now or clock.now())


def price(item, special=None):
    return PRICES[item] - (1 if item == special else 0)


def payday(data, now=None):
    """Settle up if a new week has begun. Returns the payslip, or None."""
    this = week(now)
    soon = time.strftime("%G-W%V", time.localtime(time.mktime(now or clock.now()) + 14 * 86400))
    if data["payday"] > soon:           # the clock was far ahead once: count from today again
        data["payday"] = this
    if not data["payday"]:                  # the first week: nothing to pay out yet
        data["payday"] = this
        return None
    if this <= data["payday"]:              # same week, or the clock was turned back
        return None
    wages = min(data["coins"], WAGE * len(STAFF))       # a broke cafe pays what it has
    salary = min(data["coins"] - wages, max(0, data["takings"] - wages) // SHARE)
    data["coins"] -= wages + salary
    data["wallet"] += salary
    data["books"] = {"week": data["payday"], "takings": data["takings"], "wages": wages, "salary": salary}
    data["takings"], data["payday"] = 0, this
    return data["books"]


def spend(data, cost):
    """A customer treating themself. Returns what was paid; 0 means it was on the house."""
    if cost > data["wallet"]:
        return 0
    data["wallet"] -= cost
    data["coins"] += cost                   # straight back into the till
    data["takings"] += cost
    return cost
