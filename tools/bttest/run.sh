#!/usr/bin/env bash
# Throwaway Deckpass Bluetooth test. No root needed (that is what it tests).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dir="$HOME/.local/share/deckpass-bttest"
unit="$HOME/.config/systemd/user/deckpass-bttest.service"
name=deckpass-bttest.service

case "${1:-}" in
  start)
    mkdir -p "$dir" "$(dirname "$unit")"
    cp "$here/helper.py" "$dir/helper.py"
    if [ ! -x "$dir/venv/bin/python" ] || ! "$dir/venv/bin/python" -c 'import dbus_fast' 2>/dev/null; then
      echo "Downloading one Python package (needs internet, only this once)..."
      python3 -m venv "$dir/venv"
      "$dir/venv/bin/pip" install -q 'dbus-fast==5.2.0'
    fi
    cat > "$unit" <<UNIT
[Unit]
Description=Deckpass Bluetooth test (throwaway)

[Service]
ExecStart="$dir/venv/bin/python" "$dir/helper.py"
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
UNIT
    systemctl --user daemon-reload
    systemctl --user enable -q "$name"
    systemctl --user restart "$name"
    sleep 4
    tail -n 5 "$dir/log.txt" 2>/dev/null || true
    echo "Started. It keeps running in the background. See the log with: ./run.sh log"
    ;;
  log)    tail -n 40 "$dir/log.txt" ;;
  block)  [ -n "${2:-}" ] || { echo "usage: ./run.sh block PEER_ID"; exit 1; }
          echo "$2" >> "$dir/blocked"; echo "Blocked $2" ;;
  unblock) rm -f "$dir/blocked"; echo "Block list cleared" ;;
  stop)   systemctl --user disable --now "$name"; echo "Stopped" ;;
  remove) systemctl --user disable --now "$name" 2>/dev/null || true
          rm -f "$unit"; rm -rf "$dir"; systemctl --user daemon-reload
          echo "Removed" ;;
  *)      echo "usage: ./run.sh start|log|block ID|unblock|stop|remove"; exit 1 ;;
esac
