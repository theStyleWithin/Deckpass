#!/usr/bin/env bash
# Builds Deckpass-x86_64.AppImage. Usage: app/build_appimage.sh WORK_DIR OUTPUT_DIR
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mkdir -p "$1" && cd "$1" && pwd)"
out="$(mkdir -p "$2" && cd "$2" && pwd)"
cd "$work"

get() { [ -f "$1" ] || curl -fsSL -o "$1" "$2"; }
get mm.tar.bz2 https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.0.5-0.tar.bz2
get appimagetool https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
get runtime https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64
mkdir -p mm && tar -xjf mm.tar.bz2 -C mm bin/micromamba
chmod +x appimagetool

rm -rf AppDir
# A Python built for old system libraries, so it also runs on SteamOS
CONDA_OVERRIDE_GLIBC=2.28 ./mm/bin/micromamba create -y -q -r "$work/root" -p "$work/AppDir/python" \
  -c conda-forge --override-channels python=3.12 pip
py="$work/AppDir/python"
"$py/bin/python3" -m pip install -q --only-binary=:all: --root-user-action=ignore \
  --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 \
  --target "$py/lib/python3.12/site-packages" --upgrade pygame-ce==2.5.5

# drop what the app never uses
rm -rf "$py"/{include,share,conda-meta,man} "$py"/lib/{tcl*,tk*,itcl*,pkgconfig} \
  "$py"/lib/libtcl* "$py"/lib/libtk* \
  "$py"/lib/python3.12/{ensurepip,idlelib,tkinter,test,lib2to3,turtledemo} \
  "$py"/lib/python3.12/site-packages/{pip,pip-*,pygame/tests,pygame/docs,pygame/examples}
find "$py" -name __pycache__ -type d -prune -exec rm -rf {} +

mkdir -p AppDir/app/music
cp "$repo"/app/{deckpass,art,pads,state,games,me,setup_screens,library,player,player_screen}.py AppDir/app/
cp "$repo"/assets/music/*.mp3 AppDir/app/music/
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
"$py/bin/python3" -I - "$repo/app" AppDir/deckpass.png <<'ICON'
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
ARCH=x86_64 ./appimagetool --appimage-extract-and-run --no-appstream \
  --runtime-file runtime AppDir "$out/Deckpass-x86_64.AppImage"
