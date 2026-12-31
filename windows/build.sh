#!/bin/sh
# Builds the two Windows downloads on Linux.   windows/build.sh WORK_DIR OUTPUT_DIR
# Needs: nsis, mingw-w64, curl, unzip, and a Python 3.12 named in PYTHON312 (for compiling ahead).
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
out=$(mkdir -p "$2" && cd "$2" && pwd)
version=${VERSION:-0.1.0}
py=${PYTHON312:-python3.12}
"$py" -c 'import sys; assert sys.version_info[:2] == (3, 12)'
cd "$work"

[ -s python.zip ] || curl -fsSL -o python.zip https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip
winrt=3.2.1
rm -rf wheels && "$py" -m pip download -q --no-deps --only-binary=:all: --platform win_amd64 --python-version 3.12 \
  --implementation cp --abi cp312 --abi abi3 --abi none -d wheels \
  pygame-ce==2.5.5 cryptography==46.0.3 cffi==2.1.1 bleak==1.1.1 typing_extensions==4.16.0 \
  winrt-runtime==$winrt winrt-Windows.Foundation==$winrt winrt-Windows.Foundation.Collections==$winrt \
  winrt-Windows.Devices.Bluetooth==$winrt winrt-Windows.Devices.Bluetooth.Advertisement==$winrt \
  winrt-Windows.Devices.Bluetooth.GenericAttributeProfile==$winrt winrt-Windows.Devices.Enumeration==$winrt \
  winrt-Windows.Devices.Radios==$winrt winrt-Windows.Storage.Streams==$winrt

rm -rf root && mkdir -p root/python/Lib/site-packages root/app/music root/app/hd
unzip -q python.zip -d root/python
for wheel in wheels/*.whl; do unzip -oq "$wheel" -d root/python/Lib/site-packages; done
printf 'python312.zip\r\n.\r\nLib\\site-packages\r\n..\\app\r\n' > root/python/python312._pth

# slim: the launcher is our program, and nothing here touches databases, web servers or installers
( cd root/python
  rm -f python.exe pythonw.exe python.cat _sqlite3.pyd sqlite3.dll _ssl.pyd libssl-3.dll _msi.pyd \
        _zoneinfo.pyd _bz2.pyd _wmi.pyd
  cd Lib/site-packages
  rm -rf pygame/tests pygame/docs pygame/examples pygame/__pyinstaller ./*.dist-info/RECORD
  find . -name '*.pyi' -delete
  find . -name '*.pxd' -delete
  find . -name '*.h' -delete )

# Linux-only parts of the game stay out
cp "$repo"/app/*.py "$repo"/app/gamecontrollerdb.txt root/app/
git -C "$repo" describe --tags > root/app/RELEASE 2>/dev/null || rm -f root/app/RELEASE   # for DEBUG MODE
rm root/app/passing.py root/app/tray.py
cp "$repo"/assets/music/*.mp3 root/app/music/
cp "$repo"/assets/hd/*.png "$repo"/assets/hd/*.jpg "$repo"/assets/hd/*.ogg root/app/hd/
cp "$repo/LICENSE.md" root/
"$py" -I -B -c 'import pygame' 2>/dev/null || "$py" -m pip install -q pygame-ce==2.5.5
"$py" -B "$repo/windows/make_icon.py" "$repo/app" "$work/deckpass"
cp deckpass.png root/

# compiled ahead, so no start ever waits for it
"$py" -m compileall -q -j0 --invalidation-mode unchecked-hash -s "$work/root" -p . root/app root/python/Lib >/dev/null

comma=$(echo "$version.0" | tr . ,)
sed -e "s/VER_COMMA/$comma/" -e "s/VER_TEXT/\"$version\"/" "$repo/windows/deckpass.rc" > deckpass.rc
cp "$repo/windows/deckpass.manifest" .
x86_64-w64-mingw32-windres deckpass.rc -O coff -o deckpass.res
x86_64-w64-mingw32-gcc -O2 -s -municode -mwindows -static "$repo/windows/launcher.c" deckpass.res -o root/Deckpass.exe -lshell32

build=$version-$(find root -type f -exec sha256sum {} + | sort -k2 | sha256sum | cut -c1-8)
kb=$(du -sk root | cut -f1)
makensis -V2 -DAPP="$work/root" -DICON="$work/deckpass.ico" -DVERSION="$version" -DKB="$kb" \
  -DOUT="$out/Deckpass-setup-x64.exe" "$repo/windows/installer.nsi"
makensis -V2 -DAPP="$work/root" -DICON="$work/deckpass.ico" -DBUILD="$build" \
  -DOUT="$out/Deckpass-portable-x64.exe" "$repo/windows/portable.nsi"
du -sh root; ls -l "$out"/*.exe
