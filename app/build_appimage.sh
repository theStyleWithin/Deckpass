#!/usr/bin/env bash
# Builds Deckpass-ARCH.AppImage on an x86_64 computer.
# Usage: app/build_appimage.sh WORK_DIR OUTPUT_DIR [x86_64|aarch64]
# aarch64 is for ARM handhelds running Linux, such as an AYN Thor with ROCKNIX.
# With DECKPASS_TOOL=1 it builds Deckpass-Maintenance-ARCH.AppImage instead: the research tool, not the game.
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
# the launcher at the front of the file: one dated release, checked, so a build never changes under us
runtime="runtime-20251108-$arch"
get "$runtime" "https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-$arch"
case "$arch" in
  x86_64) sum=2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d ;;
  aarch64) sum=00cbdfcf917cc6c0ff6d3347d59e0ca1f7f45a6df1a428a0d6d8a78664d87444 ;;
esac
echo "$sum  $runtime" | sha256sum -c --quiet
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

# Slim it down. The python program is complete by itself, so the shared copy of it is a second one;
# the rest is build tools, and libraries for things Deckpass never does (terminals, databases, Tk).
lib="$py/lib"; dyn="$lib/python3.12/lib-dynload"
find "$py/bin" -mindepth 1 ! -name python3.12 ! -name python3 -delete
rm -rf "$lib"/libpython* "$lib"/lib{sqlite3,ncurses,ncursesw,readline,history,panel,panelw,menu,menuw,form,formw,gomp,itm,quadmath}.so* \
  "$lib"/{sqlite*,thread*,cmake,terminfo} "$py"/x86_64-conda-linux-gnu "$py"/aarch64-conda-linux-gnu "$py"/compiler_compat \
  "$dyn"/{_sqlite3,_tkinter,readline,_curses,_curses_panel}.*.so "$dyn"/_test* "$dyn"/xx* \
  "$lib"/python3.12/{config-3.12-*,pydoc_data,unittest,turtle.py} \
  "$lib"/python3.12/site-packages/{setuptools,setuptools-*,wheel,wheel-*,pycparser,pycparser-*,packaging,packaging-*,_distutils_hack,distutils-precedence.pth,bin}
# Debugging notes inside the programs are of no use to a player. Python's own libraries only:
# the ones that came in pip packages have been rewired, and stripping can break those.
if [ "$arch" = x86_64 ]; then strip=strip; else strip=aarch64-linux-gnu-strip; fi
if command -v "$strip" >/dev/null; then
  "$strip" --strip-unneeded "$py"/bin/python3.12 "$dyn"/*.so
  # some .so files here are little text notes for compilers, which strip rightly refuses
  find "$lib" -maxdepth 1 -type f -name '*.so.*' -exec "$strip" --strip-unneeded {} \;
else
  echo "no $strip here: the $arch build keeps its debugging notes"
fi
# Python's Windows and macOS helper scripts, and Tcl database leftovers: never run here, and virus scanners
# that guess from scripts have been known to take against them
rm -rf "$lib"/python3.12/venv "$lib"/python3.12/ctypes/macholib/fetch_macholib* "$lib"/{tdbc*,sqlite*}
find "$py" -name __pycache__ -type d -prune -exec rm -rf {} +
# Files only a developer or a compiler reads: test leftovers, helper scripts, static libraries, headers and hints.
# The game never opens them. Build in a neutral folder (say /tmp/deckpass-build): it gets written into Python's files.
rm -rf "${py:?}"/etc "${py:?}"/ssl/misc "${py:?}"/.mambarc
rm -f "${lib:?}"/*.a "${lib:?}"/libgcc_s.so "${lib:?}"/libgcc_s_asneeded.so \
  "${lib:?}"/python3.12/_sysconfigdata*.orig "${lib:?}"/python3.12/ctypes/macholib/README.ctypes \
  "${lib:?}"/python3.12/email/architecture.rst
find "${lib:?}"/python3.12 \( -name '*.h' -o -name '*.pyi' -o -name '*.pxd' \) -type f -delete

name=Deckpass module=deckpass desk=deckpass category=Game out_name=Deckpass
if [ -n "${DECKPASS_TOOL:-}" ]; then
  name="Deckpass Maintenance" module=maint desk=deckpass-maintenance category=Utility out_name=Deckpass-Maintenance
  # it draws a window, listens to the game and reads BlueZ's list: no card code
  rm -rf "$py"/lib/python3.12/site-packages/{cryptography,cryptography-*,cffi,cffi-*,_cffi_backend*}
  mkdir -p AppDir/app
  cp "$repo"/maintenance/*.py AppDir/app/
  cp "$repo"/app/{art,bakecase,clock,family,hardware,me,store,version}.py AppDir/app/
  git -C "$repo" describe --tags > AppDir/app/RELEASE 2>/dev/null || rm -f AppDir/app/RELEASE
  cp "$repo/LICENSE.md" AppDir/
else
mkdir -p AppDir/app/music
cp "$repo"/app/*.py "$repo"/app/gamecontrollerdb.txt AppDir/app/
# Windows-only parts of the game stay out
rm AppDir/app/{winpassing,winshell,winstart,wintray}.py
git -C "$repo" describe --tags > AppDir/app/RELEASE 2>/dev/null || rm -f AppDir/app/RELEASE  
cp "$repo"/assets/music/*.mp3 AppDir/app/music/
mkdir -p AppDir/app/hd
cp "$repo"/assets/hd/*.png "$repo"/assets/hd/*.jpg "$repo"/assets/hd/*.ogg AppDir/app/hd/
cp "$repo/LICENSE.md" AppDir/
fi

cat > AppDir/AppRun <<RUN
#!/bin/sh
here="\$(dirname "\$(readlink -f "\$0")")"
exec "\$here/python/bin/python3" -I -B -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); import $module; $module.main()' "\$here/app" "\$@"
RUN
chmod +x AppDir/AppRun
cat > "AppDir/$desk.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=$name
Exec=AppRun
Icon=deckpass
Categories=$category;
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
# Compile everything now. The finished app cannot write to itself, so without this Python would
# compile the whole program again at every single launch
find AppDir -name __pycache__ -type d -prune -exec rm -rf {} +
"$tools/bin/python3" -m compileall -q -j0 --invalidation-mode unchecked-hash -s AppDir -p / \
  AppDir/app AppDir/python/lib/python3.12 >/dev/null
ARCH="$arch" ./appimagetool --appimage-extract-and-run --no-appstream \
  --runtime-file "$runtime" AppDir "$out/$out_name-$arch.AppImage"
