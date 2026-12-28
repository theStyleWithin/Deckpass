#!/usr/bin/env bash
# Builds Deckpass-ARCH.AppImage on an x86_64 computer.
# Usage: app/build_appimage.sh WORK_DIR OUTPUT_DIR [x86_64|aarch64]
# aarch64 is for ARM handhelds running Linux, such as an AYN Thor with ROCKNIX.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mkdir -p "$1" && cd "$1" && pwd)"
out="$(mkdir -p "$2" && cd "$2" && pwd)"
cd "$work"

arch="${3:-x86_64}"
case "$arch" in
  x86_64) conda=linux-64 ;;
  aarch64) conda=linux-aarch64 ;;
  *) echo "unknown architecture: $arch" >&2; exit 1 ;;
esac

get() { [ -f "$1" ] || curl -fsSL -o "$1" "$2"; }
get mm.tar.bz2 https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.0.5-0.tar.bz2
get appimagetool https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
get "runtime-$arch" "https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-$arch"
mkdir -p mm && tar -xjf mm.tar.bz2 -C mm bin/micromamba
chmod +x appimagetool

rm -rf AppDir
# A Python built for old system libraries, so it also runs on SteamOS
CONDA_OVERRIDE_GLIBC=2.28 ./mm/bin/micromamba create -y -q -r "$work/root" -p "$work/AppDir/python" \
  --platform "$conda" -c conda-forge --override-channels python=3.12 pip
py="$work/AppDir/python"

# This computer's own Python fetches and draws for the other architecture
tools="$work/tools"
if [ "$arch" = x86_64 ]; then
  tools="$py"
elif [ ! -x "$tools/bin/python3" ]; then
  ./mm/bin/micromamba create -y -q -r "$work/root" -p "$tools" -c conda-forge --override-channels python=3.12 pip
  "$tools/bin/python3" -m pip install -q --root-user-action=ignore pygame-ce==2.5.5
fi
"$tools/bin/python3" -m pip install -q --only-binary=:all: --root-user-action=ignore \
  --platform "manylinux_2_28_$arch" --platform "manylinux2014_$arch" --python-version 3.12 \
  --implementation cp --abi cp312 --abi abi3 --abi none \
  --target "$py/lib/python3.12/site-packages" --upgrade pygame-ce==2.5.5 dbus-fast==5.2.0 cryptography==46.0.3

# drop what the app never uses
rm -rf "$py"/{include,share,conda-meta,man} "$py"/lib/{tcl*,tk*,itcl*,pkgconfig} \
  "$py"/lib/libtcl* "$py"/lib/libtk* \
  "$py"/lib/python3.12/{ensurepip,idlelib,tkinter,test,lib2to3,turtledemo} \
  "$py"/lib/python3.12/site-packages/{pip,pip-*,pygame/tests,pygame/docs,pygame/examples}
find "$py" -name __pycache__ -type d -prune -exec rm -rf {} +

mkdir -p AppDir/app/music
cp "$repo"/app/*.py AppDir/app/
cp "$repo"/assets/music/*.mp3 AppDir/app/music/
mkdir -p AppDir/app/hd
cp "$repo"/assets/hd/*.png AppDir/app/hd/
cp "$repo/LICENSE.md" AppDir/

cat > AppDir/AppRun <<'RUN'
#!/bin/sh
here="$(dirname "$(readlink -f "$0")")"
exec "$here/python/bin/python3" -I -B -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); import deckpass; deckpass.main()' "$here/app" "$@"
RUN
chmod +x AppDir/AppRun
cat > AppDir/deckpass.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Deckpass
Exec=AppRun
Icon=deckpass
Categories=Game;
DESK
"$tools/bin/python3" -I -B - "$repo/app" AppDir/deckpass.png <<'ICON'
import sys, pygame
sys.path.insert(0, sys.argv[1])
import art
s = pygame.Surface((32, 32), pygame.SRCALPHA)
s.fill(art.WALL)
art.handheld(s, 6, 18, art.TEAL)
s.fill(art.WHITE, (11, 7, 9, 9)); s.fill(art.INK, (20, 9, 3, 4))
pygame.image.save(pygame.transform.scale(s, (256, 256)), sys.argv[2])
ICON
find AppDir -name __pycache__ -type d -prune -exec rm -rf {} +
ARCH="$arch" ./appimagetool --appimage-extract-and-run --no-appstream \
  --runtime-file "runtime-$arch" AppDir "$out/Deckpass-$arch.AppImage"
