"""The computer's own time: the clock on the cafe wall, and what the sky outside is doing."""
import locale
import time

force = None            # a phase to show whatever the time is (tests and screenshots)
force_season = None
force_holiday = False    # a name or None to pretend; False reads the calendar
off = set()              # effects the player has switched off
_zone = [0.0]
_long = []

PHASES = (("night", 0), ("sunrise", 6), ("day", 8), ("sunset", 17), ("night", 20))


def now():
    """Local time, following a change of time zone while the game is running."""
    if hasattr(time, "tzset") and time.monotonic() - _zone[0] > 10:
        _zone[0] = time.monotonic()
        time.tzset()
    return time.localtime()


# Game time: an hour a minute, for anyone who would rather not wait for the real day. It only moves
# the sky, greetings and the doormen; the clock on screen, calendar, journal and play time stay real.
SPEED, FIRST_HOUR = 60, 13      # game seconds a real second; where it starts, just before the shift change
fast, _since = False, 0.0


def set_fast(on):
    global fast, _since
    if on and not fast:
        _since = time.monotonic()
    fast = bool(on)


def game():
    """The time of day the cafe lives by."""
    t = now()
    if not fast:
        return t
    seconds = int(FIRST_HOUR * 3600 + (time.monotonic() - _since) * SPEED) % 86400
    return time.struct_time((t.tm_year, t.tm_mon, t.tm_mday, seconds // 3600, seconds // 60 % 60, seconds % 60,
                             t.tm_wday, t.tm_yday, t.tm_isdst))


def phase(hour=None):
    if force and hour is None:
        return force
    if hour is None and "daynight" in off:
        return "night"
    hour = game().tm_hour if hour is None else hour
    return [name for name, start in PHASES if hour >= start][-1]


def southern():
    """South of the equator the clocks go forward for January, not July."""
    year = now().tm_year
    january, july = (time.localtime(time.mktime((year, month, 15, 12, 0, 0, 0, 0, -1))) for month in (1, 7))
    return january.tm_isdst > 0 and july.tm_isdst == 0


def season(month=None, south=None):
    """The season to show: "plain" is the cafe's own rainy night, with seasons switched off."""
    if month is None and "seasons" in off:
        return "plain"
    return true_season(month, south)


def true_season(month=None, south=None):
    if force_season and month is None:
        return force_season
    month = now().tm_mon if month is None else month
    if southern() if south is None else south:
        month = (month + 5) % 12 + 1
    return ("winter", "spring", "summer", "autumn")[month % 12 // 3]


def holiday(t=None):
    """The holiday the date falls in, or None."""
    if t is None and force_holiday is not False:
        return force_holiday
    t = t or now()
    day = t.tm_mon, t.tm_mday
    if day >= (12, 27) or day <= (1, 2):
        return "new year"
    if (12, 1) <= day:
        return "holidays"
    if (10, 15) <= day <= (10, 31):
        return "halloween"
    if (2, 7) <= day <= (2, 14):
        return "valentine"
    return None


def decorations():
    """The holiday to dress the cafe for, unless that is switched off."""
    return None if "holidays" in off else holiday()


def system_24h():
    """Does this computer's language setting write 17:00 rather than 5 PM?"""
    if not _long:
        try:
            was = locale.setlocale(locale.LC_TIME)
            name = locale.setlocale(locale.LC_TIME, "")
            form = locale.nl_langinfo(locale.T_FMT)
            locale.setlocale(locale.LC_TIME, was)
            _long.append(name not in ("C", "POSIX", "C.UTF-8") and any(k in form for k in ("%H", "%T", "%R")))
        except (locale.Error, AttributeError, ValueError):
            _long.append(False)
    return _long[0]


def long_form(choice):
    """The player's pick ("12" or "24"), or what the computer's language setting does."""
    return system_24h() if choice == "auto" else choice == "24"


def text(long=None, t=None):
    t = t or now()
    if system_24h() if long is None else long:
        return f"{t.tm_hour:02}:{t.tm_min:02}"
    return f"{t.tm_hour % 12 or 12}:{t.tm_min:02} {'PM' if t.tm_hour >= 12 else 'AM'}"
