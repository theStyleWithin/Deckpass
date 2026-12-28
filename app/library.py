"""Your own songs. Only their locations are saved; files are never copied or changed."""
import json
import os
import struct
import wave
from pathlib import Path

KINDS = ("mp3", "ogg", "flac", "wav")
SCAN_LIMIT = 2000


def is_song(path):
    return str(path).lower().rsplit(".", 1)[-1] in KINDS


def _mp3_seconds(f, size):
    head = f.read(10)
    start = 0
    if head[:3] == b"ID3":
        start = 10 + (head[6] << 21 | head[7] << 14 | head[8] << 7 | head[9])
    f.seek(start)
    data = f.read(8192)
    for i in range(len(data) - 4):
        a, b, c, d = data[i:i + 4]
        if a != 0xFF or b & 0xE0 != 0xE0:
            continue
        version, layer = (b >> 3) & 3, (b >> 1) & 3
        rate_i, bit_i = (c >> 2) & 3, c >> 4
        if version == 1 or layer != 1 or rate_i == 3 or bit_i in (0, 15):
            continue
        rate = (44100, 48000, 32000)[rate_i] >> (0 if version == 3 else 1 if version == 2 else 2)
        table = ((32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320) if version == 3
                 else (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160))
        samples = 1152 if version == 3 else 576
        for tag in (b"Xing", b"Info"):          # variable bit rate files say their length
            at = data.find(tag, i, i + 64)
            if at >= 0 and data[at + 7] & 1:
                return struct.unpack(">I", data[at + 8:at + 12])[0] * samples / rate
        return (size - start - i) * 8 / (table[bit_i - 1] * 1000)
    return 0


def seconds(path):
    """Length of a song, or 0 if it can't be told."""
    try:
        path = Path(path)
        kind, size = path.suffix.lower(), path.stat().st_size
        if kind == ".wav":
            with wave.open(str(path)) as w:
                return w.getnframes() / w.getframerate()
        with path.open("rb") as f:
            if kind == ".mp3":
                return _mp3_seconds(f, size)
            if kind == ".flac":
                head = f.read(42)
                bits = int.from_bytes(head[18:26], "big")
                return (bits & (1 << 36) - 1) / (bits >> 44) if head[:4] == b"fLaC" else 0
            if kind == ".ogg":
                head = f.read(4096)
                at = head.find(b"\x01vorbis")
                rate = struct.unpack("<I", head[at + 12:at + 16])[0]
                f.seek(max(0, size - 65536))
                tail = f.read()
                last = tail.rfind(b"OggS")
                return struct.unpack("<Q", tail[last + 6:last + 14])[0] / rate if at >= 0 else 0
    except (OSError, ValueError, ZeroDivisionError, IndexError, struct.error, wave.Error, EOFError):
        pass
    return 0


def listing(folder):
    """(folders, songs) directly inside a folder, hidden ones left out."""
    folders, songs = [], []
    try:
        for entry in os.scandir(folder):
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                folders.append(Path(entry.path))
            elif is_song(entry.name):
                songs.append(Path(entry.path))
    except OSError:
        pass
    key = lambda p: p.name.lower()
    return sorted(folders, key=key), sorted(songs, key=key)


class Library:
    def __init__(self, folder):
        self.path = Path(folder) / "music.json"
        self.songs, self.playlists = [], []     # {"path", "seconds"}, {"name", "paths"}
        try:
            saved = json.loads(self.path.read_text())
            self.songs = [s for s in saved["songs"] if isinstance(s, dict)
                          and isinstance(s.get("path"), str) and isinstance(s.get("seconds"), (int, float))]
            self.playlists = [p for p in saved["playlists"] if isinstance(p, dict)
                              and isinstance(p.get("name"), str) and isinstance(p.get("paths"), list)]
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            pass

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"songs": self.songs, "playlists": self.playlists}))
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    def has(self, path):
        return any(s["path"] == str(path) for s in self.songs)

    def add(self, path):
        if not is_song(path) or self.has(path):
            return False
        self.songs.append({"path": str(path), "seconds": seconds(path)})
        return True

    def add_folder(self, folder):
        added = 0
        for top, names, files in os.walk(folder):
            names[:] = sorted(n for n in names if not n.startswith("."))
            for name in sorted(files):
                if added >= SCAN_LIMIT:
                    return added
                if not name.startswith("."):
                    added += self.add(Path(top) / name)
        return added

    def remove(self, path):
        """Forget a song. The file itself is left alone."""
        self.songs = [s for s in self.songs if s["path"] != path]
        for plist in self.playlists:
            plist["paths"] = [p for p in plist["paths"] if p != path]

    def relocate(self, old, new):
        if not is_song(new) or (self.has(new) and str(new) != old):
            return False
        for song in self.songs:
            if song["path"] == old:
                song["path"], song["seconds"] = str(new), seconds(new)
        for plist in self.playlists:
            plist["paths"] = [str(new) if p == old else p for p in plist["paths"]]
        return True

    def new_playlist(self):
        n = 1
        while any(p["name"] == f"PLAYLIST {n}" for p in self.playlists):
            n += 1
        self.playlists.append({"name": f"PLAYLIST {n}", "paths": []})
        return len(self.playlists) - 1
