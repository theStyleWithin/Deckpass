#!/bin/sh
# Installs Deckpass from the .tar.gz.   sudo ./install.sh          to install
#                                       sudo ./install.sh remove   to take it away again
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
[ "$(id -u)" = 0 ] || { echo "Run this with sudo." >&2; exit 1; }
if [ "${1:-}" = remove ]; then
  rm -rf /opt/deckpass /usr/share/licenses/deckpass-bin
  rm -f /usr/bin/deckpass /usr/share/applications/deckpass.desktop /usr/share/icons/hicolor/256x256/apps/deckpass.png
  echo "Removed. Your saves are still in ~/.local/share/deckpass."
  exit 0
fi
rm -rf /opt/deckpass
mkdir -p /opt /usr/bin /usr/share
cp -R "$here/files/opt/deckpass" /opt/
cp -R "$here/files/usr/." /usr/
echo "Installed. Open Deckpass from your app menu, or run: deckpass"
