# Uploading Deckpass to the AUR

For whoever uploads it. These files were written by an AI agent (Claude) for theStyleWithin. Say so if asked.
The AUR submission guidelines had no rule against that when checked on 2026-12-28; read them again first.

Package name: `deckpass-bin` (it repackages the released AppImages). Check the name is still free.

1. Make an account at https://aur.archlinux.org and add your SSH key to it.
2. `git clone ssh://aur@aur.archlinux.org/deckpass-bin.git`
3. Copy in `PKGBUILD`, `.SRCINFO`, `deckpass`, `deckpass.desktop` and `LICENSE`. Not this file.
4. Test on Arch: `makepkg -si`
5. `git add -A`, commit and `git push`.

For a new version: change `pkgver`, run `updpkgsums`, then `makepkg --printsrcinfo > .SRCINFO`.
