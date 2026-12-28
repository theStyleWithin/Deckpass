"""An example plugin: greets each visitor and counts them. Copy it to start your own."""
NAME = "Hello"
ABOUT = "SAYS HELLO TO EVERY VISITOR"


def start(api):
    file = api.folder / "count.txt"
    api.count = int(file.read_text()) if file.is_file() else 0


def visitor(api, who):
    api.count += 1
    (api.folder / "count.txt").write_text(str(api.count))
    api.say(f"HELLO NUMBER {api.count}, {who['name'] or 'STRANGER'}!")
