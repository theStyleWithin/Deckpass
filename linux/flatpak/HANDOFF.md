# Deckpass and Flathub

**Do not submit this to Flathub as things stand.** Their Generative AI policy (read on 2026-12-28,
https://docs.flathub.org/docs/for-app-authors/requirements) says manifests must not contain AI-generated or
AI-assisted content, disclosed or not, and that AI tools must not open submissions. These files, and much of
Deckpass, were written by an AI agent (Claude) for theStyleWithin. Passing them off as handwritten can get
the submitter banned.

If Flathub changes that rule, whoever submits still has to:

1. Disclose the AI-written parts: the manifest, metadata and the game's code.
2. Build libraries from source. This manifest installs ready-made Python wheels.
3. Point the game's source at a tagged release with a checksum, not at the local folder.
4. Test with `flatpak run org.flatpak.Builder` and their linter.
5. Verify the ID `io.github.theStyleWithin.Deckpass` with the GitHub account that owns it.
6. Open the pull request and write its messages themselves.

## Building it for yourself, which needs nobody's permission

From the repository folder:

```bash
flatpak-builder --user --install --force-clean --install-deps-from=flathub build-flatpak linux/flatpak/io.github.theStyleWithin.Deckpass.yml
```

Passing runs only while the cafe is open, and `ADD TO STEAM` is not offered. Passing and the tray icon
have not been tried inside the sandbox.
