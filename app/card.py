"""The profile card that travels between devices: building, signing, checking.

Everything received is untrusted, so parse() keeps only known fields, cuts them
to size, and refuses anything that is not signed by the key it names.
"""
import base64
import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

import looks
import pottery
import state
from hardware import DEVICES, OS_MAX
from recipes import INGREDIENTS

VERSION = 1
PIECE, PIECES = 500, 32
MAX_CARD = PIECE * PIECES
MAX_PICTURE = 9000
PICTURE_SIDE = 96
NAME_MAX, STATUS_MAX, GAME_MAX = 16, 24, 40


def load_key(path):
    """This device's signing key, made on first use and readable only by its owner."""
    try:
        return Ed25519PrivateKey.from_private_bytes(path.read_bytes())
    except (OSError, ValueError):
        key = Ed25519PrivateKey.generate()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o600)
        path.write_bytes(key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                           serialization.NoEncryption()))
        return key


def public_bytes(key):
    return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def id_for(public):
    return hashlib.sha256(public).hexdigest()[:16]


def clean(value, limit):
    if not isinstance(value, str):
        return ""
    return "".join(c for c in value if c.isprintable())[:limit].strip()


def totals(value):
    """The five numbers of a record, or None if it is anything else."""
    if isinstance(value, list) and len(value) == 5 and all(type(n) is int and 0 <= n <= 99999 for n in value):
        return value
    return None


def jpeg_size(data):
    """(width, height) from a JPEG's header, without decoding it. None if not one."""
    if data[:2] != b"\xff\xd8":
        return None
    at = 2
    while at + 9 < len(data):
        if data[at] != 0xFF:
            return None
        marker = data[at + 1]
        if marker == 0xFF:
            at += 1
            continue
        if marker in (0xC0, 0xC1, 0xC2):
            return (int.from_bytes(data[at + 7:at + 9], "big"), int.from_bytes(data[at + 5:at + 7], "big"))
        at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
    return None


def build(key, name, status, picture, last="", favorites=(), most=(), device="", system="", bring="", look=None, cafe=None, record=None, pots=None):
    if len(picture) > MAX_PICTURE:
        picture = b""
    body = {"v": VERSION, "key": public_bytes(key).hex(), "name": clean(name, NAME_MAX),
            "status": clean(status, STATUS_MAX), "picture": base64.b64encode(picture).decode(),
            "last": clean(last, GAME_MAX), "fav": [clean(g, GAME_MAX) for g in favorites][:3],
            "most": [clean(g, GAME_MAX) for g in most][:3],
            "device": device if device in DEVICES else "", "os": clean(system, OS_MAX), "bring": bring if bring in INGREDIENTS else ""}
    if looks.clean(look):
        body["look"] = looks.clean(look)
    if totals(record):
        body["record"] = totals(record)
    if pottery.packed(pots):
        body["pots"] = pots
    data = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
    if state.unpack(cafe):             # only if there is room: the rest of the card matters more
        body["cafe"] = cafe
        longer = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        if len(longer) + 64 <= MAX_CARD:
            data = longer
    signed = key.sign(data) + data
    if len(signed) > MAX_CARD:
        raise ValueError("card too large")
    return signed


def parse(signed):
    """A safe dict from a received card, or ValueError."""
    if not 64 < len(signed) <= MAX_CARD:
        raise ValueError("bad size")
    try:
        body = json.loads(signed[64:].decode())
        public = bytes.fromhex(body["key"])
        Ed25519PublicKey.from_public_bytes(public).verify(signed[:64], signed[64:])
        if body["v"] != VERSION:
            raise ValueError("unknown version")
        picture = base64.b64decode(body.get("picture") or "", validate=True)
        games = {k: [clean(g, GAME_MAX) for g in body.get(k, [])[:3]] for k in ("fav", "most")}
    except (InvalidSignature, KeyError, TypeError, AttributeError, RecursionError, UnicodeError) as e:
        raise ValueError(f"bad card: {type(e).__name__}") from e
    size = jpeg_size(picture)
    if len(picture) > MAX_PICTURE or size is None or max(size) > PICTURE_SIDE or min(size) < 1:
        picture = b""
    return {"id": id_for(public), "name": clean(body.get("name"), NAME_MAX) or "SOMEONE",
            "status": clean(body.get("status"), STATUS_MAX), "picture": picture,
            "last": clean(body.get("last"), GAME_MAX),
            "fav": [g for g in games["fav"] if g], "most": [g for g in games["most"] if g],
            # only a family we know; never free text in that place
            "device": body.get("device") if body.get("device") in DEVICES else "",
            "os": clean(body.get("os"), OS_MAX),
            "look": looks.clean(body.get("look")),
            "record": totals(body.get("record")),
            "pots": pottery.packed(body.get("pots")),
            "cafe": body.get("cafe") if state.unpack(body.get("cafe")) else None,
            "bring": body.get("bring") if body.get("bring") in INGREDIENTS else ""}
