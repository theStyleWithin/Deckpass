#!/usr/bin/env bash
# Repacks the released AppImages as ordinary Linux packages, so they are the very same game.
# Usage: linux/package.sh APPIMAGE_DIR OUTPUT_DIR
#   APPIMAGE_DIR holds Deckpass-x86_64.appimage and Deckpass-aarch64.appimage from the release.
# Needs: squashfs-tools, dpkg-deb, rpmbuild, makepkg (pacman), bsdtar, zstd.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
in="$(cd "$1" && pwd)"
out="$(mkdir -p "$2" && cd "$2" && pwd)"
ver=0.1.0
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
chmod 755 "$work"

for arch in x86_64 aarch64; do
  # ---- Arch, CachyOS and friends: built from the very PKGBUILD the AUR would get
  m="$work/arch-$arch"; mkdir -p "$m/out" "$m/build"
  cp "$here"/aur/{PKGBUILD,deckpass,deckpass.desktop} "$m/"
  cp "$in/Deckpass-$arch.appimage" "$m/Deckpass-$ver-$arch.AppImage"
  other=aarch64; [ $arch = aarch64 ] && other=x86_64
  : > "$m/Deckpass-$ver-$other.AppImage.part"
  sed "s/^CARCH=.*/CARCH=$arch/; s/^CHOST=.*/CHOST=$arch-pc-linux-gnu/" /etc/makepkg.conf > "$m/makepkg.conf"
  chmod -R a+rwX "$m"
  ( cd "$m" && PKGDEST="$m/out" BUILDDIR="$m/build" SRCDEST="$m" PKGEXT=.pkg.tar.zst \
      su nobody -s /bin/bash -p -c "HOME='$m' makepkg --config '$m/makepkg.conf' --nodeps -f" >"$m/log" 2>&1 ) \
    || { cat "$m/log"; exit 1; }
  cp "$m"/out/*.pkg.tar.zst "$out/"

  # ---- the same files for everyone else
  tree="$work/tree-$arch"; mkdir -p "$tree"
  skip=(--exclude=.PKGINFO --exclude=.BUILDINFO --exclude=.MTREE)
  tar --zstd -xf "$m"/out/*.pkg.tar.zst -C "$tree" "${skip[@]}"

  case $arch in x86_64) deb=amd64 ;; aarch64) deb=arm64 ;; esac
  d="$work/deb-$arch"; cp -a "$tree" "$d"; mkdir -p "$d/DEBIAN"
  mv "$d/usr/share/licenses/deckpass-bin" "$d/usr/share/doc-tmp"; rmdir "$d/usr/share/licenses"
  mkdir -p "$d/usr/share/doc"; mv "$d/usr/share/doc-tmp" "$d/usr/share/doc/deckpass"
  cat > "$d/DEBIAN/control" <<CTL
Package: deckpass
Version: $ver
Architecture: $deb
Maintainer: theStyleWithin <noreply@github.com>
Installed-Size: $(du -sk "$d" | cut -f1)
Depends: libc6 (>= 2.28)
Recommends: bluez
Section: games
Priority: optional
Homepage: https://github.com/theStyleWithin/Deckpass
Description: A cozy pixel cafe gaming hub
 Plan play sessions, keep a game journal, and pass other players nearby.
CTL
  dpkg-deb --root-owner-group -Zxz --build "$d" "$out/deckpass_${ver}_$deb.deb" >/dev/null

  cat > "$work/deckpass-$arch.spec" <<SPEC
%global __os_install_post %{nil}
%global _build_id_links none
%global debug_package %{nil}
Name: deckpass
Version: $ver
Release: 1
Summary: A cozy pixel cafe gaming hub
License: LicenseRef-REE-2.0
URL: https://github.com/theStyleWithin/Deckpass
AutoReqProv: no
Recommends: bluez
%description
Plan play sessions, keep a game journal, and pass other players nearby.
%install
mkdir -p %{buildroot}
cp -a $tree/. %{buildroot}/
%files
/opt/deckpass
/usr/bin/deckpass
/usr/share/applications/deckpass.desktop
/usr/share/icons/hicolor/256x256/apps/deckpass.png
%license /usr/share/licenses/deckpass-bin/LICENSE.md
SPEC
  rpmbuild -bb --quiet --target "$arch-linux" --define "_topdir $work/rpm-$arch" \
    --define "_binary_payload w9.xzdio" "$work/deckpass-$arch.spec" >"$work/rpm.log" 2>&1 || { cat "$work/rpm.log"; exit 1; }
  cp "$work/rpm-$arch"/RPMS/*/*.rpm "$out/"

  # ---- and a plain archive for any other distribution
  t="$work/deckpass-$ver-linux-$arch"; mkdir -p "$t"; cp -a "$tree"/. "$t/files"
  cp "$here/install.sh" "$t/"
  tar -C "$work" --owner=0 --group=0 -czf "$out/deckpass-$ver-linux-$arch.tar.gz" "$(basename "$t")"
done
ls -l "$out"
