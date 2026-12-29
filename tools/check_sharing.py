"""Checks the sharing rules in docs/SHARING.md: the card holds only the listed things, never the calendar."""
import datetime as dt, json, shutil, sys, tempfile
from pathlib import Path
APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP))
import card, journal, me as profile, passing, plans, pottery, state
from store import write_json

root = Path(tempfile.mkdtemp()); home = root / "home"; home.mkdir()
me = profile.Me(root)
me.data.update(done=True, name="TESTER", status="HI", share_cafe=True, share_record=True, share_pots=True, role="adult", child=False); me.save()
saved = state.cleaned({})
saved["played"] = {"2026-12-28": "SECRETGAME"}; saved["track_games"] = True
pot = pottery.new_pot(); pot["id"] = "SECRETID"
saved["pottery"]["pots"] = [pot]
write_json(root / "cafe.json", saved)
plans.add(root, dt.datetime(2027, 1, 2, 14, 0), "SECRETPLAN WITH JOHN")
entry = journal.new("99", "SECRETJOURNALGAME"); entry["text"] = "SECRETNOTE STUCK AT THE BRIDGE"; entry["mark"] = "moment"
journal.save(root, entry)
h = passing.Helper.__new__(passing.Helper)
h.folder, h.root, h.home, h.me = root, root, home, profile.Me(root)
h.key = card.load_key(root / "key"); h.id = card.id_for(card.public_bytes(h.key))
h.build_card()
body = json.loads(h.card[64:])
text = h.card[64:].decode()
for secret in ("SECRETNOTE", "SECRETJOURNALGAME", "BRIDGE", "SECRETPLAN", "JOHN", "SECRETGAME", "2027-01-02", "2026-12-28", "14:00", "SECRETID"):
    assert secret not in text, secret
assert set(body) <= {"v", "key", "name", "status", "picture", "last", "fav", "most", "device", "os", "bring", "look", "cafe", "record", "pots"}, set(body)
assert pottery.packed(body["pots"])
assert "cafe" in body and set(body["cafe"]) == {"p", "s", "c", "g"}
assert len(body["record"]) == 5 and all(type(n) is int for n in body["record"])
for who in (dict(share_record=False), dict(share_record=True, child=True, role="child")):
    h.me.data.update(who); h.me.save(); h.me = profile.Me(root); h.build_card()
    assert "record" not in json.loads(h.card[64:]), who
h.me.data.update(share_pots=True, child=True, role="child"); h.me.save(); h.me = profile.Me(root); h.build_card()
assert "pots" not in json.loads(h.card[64:])
source = (APP / "passcore.py").read_text()
build = "\n".join(line.split("#")[0] for line in source[source.index("def build_card"):source.index("def header")].splitlines())
assert "journal" not in build and "plans" not in build and '["played"]' not in build
shutil.rmtree(root)
print("sharing rules hold: card fields", sorted(body))
