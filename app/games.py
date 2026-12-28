"""Names of installed Steam games, read from Steam's own files. Nothing is copied."""
import os
import re
import time
from pathlib import Path

NOT_GAMES = ("Proton", "Steam Linux Runtime", "Steamworks")


# Steam's files carry no age rating, so this goes by well-known names and tell-tale words. It only advises.
MATURE = re.compile(r"\b(doom|darksiders|grand theft auto|gta|resident evil|mortal kombat|call of duty|counter-strike|"
                    r"dead space|dead by daylight|diablo|elden ring|witcher|cyberpunk|hitman|far cry|mafia|postal|outlast|"
                    r"silent hill|evil within|god of war|assassin's creed|borderlands|left 4 dead|dying light|hotline miami|"
                    r"sniper elite|payday|rainbow six|battlefield|red dead|max payne|fallout|bioshock|wolfenstein|quake|"
                    r"hentai|nsfw|sex|porn|erotic|nude|adult|gore|blood|bloody|zombies?|massacre|slaughter)\b", re.I)


def looks_mature(name):
    """Does this game look violent or adult? It will miss some, and may flag a harmless one."""
    return bool(MATURE.search(name.replace("\u2019", "'")))


def pairs(text, key):
    return re.findall(r'"%s"\s+"((?:[^"\\]|\\.)*)"' % key, text)


def steam_roots(home):
    """Where Steam might keep itself."""
    home = Path(home)
    roots = [home / ".local/share/Steam", home / ".steam/steam",
             home / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]
    if os.name == "nt" and home == Path.home():
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                roots.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except OSError:
            pass
        roots += [Path(os.environ[k]) / "Steam" for k in ("ProgramFiles(x86)", "ProgramFiles") if os.environ.get(k)]
    return list(dict.fromkeys(roots))


def installed(home=None):
    """[(app id, name)] sorted by name, from every Steam library folder."""
    home = Path(home or Path.home())
    libraries = set()
    for root in steam_roots(home):
        if (root / "steamapps").is_dir():
            libraries.add((root / "steamapps").resolve())
            try:
                listing = (root / "steamapps/libraryfolders.vdf").read_text(errors="replace")
            except OSError:
                continue
            for path in pairs(listing, "path"):
                extra = Path(path.replace("\\\\", "\\")) / "steamapps"
                if extra.is_dir():
                    libraries.add(extra.resolve())
    found = {}
    for library in libraries:
        for manifest in library.glob("appmanifest_*.acf"):
            try:
                body = manifest.read_text(errors="replace")
            except OSError:
                continue
            ids, names = pairs(body, "appid"), pairs(body, "name")
            if ids and names and not names[0].startswith(NOT_GAMES):
                found[ids[0]] = names[0]
    return sorted(found.items(), key=lambda g: g[1].lower())


def vdf(text):
    """Steam's nested key/value format as dicts, with lower-case keys."""
    root, stack, key = {}, [], None
    node = root
    for quoted, brace in re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text):
        if brace == "{":
            child = node.setdefault(key or "", {})
            stack.append(node)
            node, key = child if isinstance(child, dict) else {}, None
        elif brace == "}":
            node, key = (stack.pop() if stack else root), None
        elif key is None:
            key = quoted.lower()
        else:
            node[key], key = quoted, None
    return root


def usage(home=None):
    """{app id: (last played, minutes in the last two weeks)} from Steam's records."""
    home = Path(home or Path.home())
    found = {}
    for root in steam_roots(home):
        for config in root.glob("userdata/*/config/localconfig.vdf"):
            try:
                node = vdf(config.read_text(errors="replace"))
                for part in ("userlocalconfigstore", "software", "valve", "steam", "apps"):
                    node = node[part]
                for appid, data in node.items():
                    if isinstance(data, dict):
                        last = int(data.get("lastplayed", 0) or 0)
                        recent = int(data.get("playtime2wks", 0) or 0)
                        if last > found.get(appid, (0, 0))[0]:
                            found[appid] = (last, recent)
            except (OSError, KeyError, ValueError, TypeError, AttributeError):
                continue
    return found


def played_on(day, home=None):
    """Names of the games Steam says were last started on that day ("2026-12-28"), latest first."""
    names = dict(installed(home))
    used = usage(home)
    # a damaged record can hold a time no calendar has
    found = [a for a in names if 0 < used.get(a, (0, 0))[0] < 4e9
             and time.strftime("%Y-%m-%d", time.localtime(used[a][0])) == day]
    return [names[a] for a in sorted(found, key=lambda a: -used[a][0])]


def card_games(shared, favorites, home=None):
    """(last played, favorites, most played lately): shared games only."""
    names = dict(installed(home))
    allowed = [a for a in shared if a in names]
    used = usage(home)
    played = [a for a in allowed if used.get(a, (0, 0))[0]]
    last = names[max(played, key=lambda a: used[a][0])] if played else ""
    most = sorted((a for a in allowed if used.get(a, (0, 0))[1]), key=lambda a: -used[a][1])
    return last, [names[a] for a in favorites if a in allowed][:3], [names[a] for a in most][:3]
