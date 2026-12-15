# Amazfit watch faces

Original watch faces for the **Amazfit GTR 3** (Zepp OS 1.0, round 454 × 454), built with Zepp's official
`zeus` toolkit. All artwork is drawn by the scripts in `tools/`; no third-party watch-face art is used.

| Face | Preview | Always-on |
|---|---|---|
| Apex Orbit | ![](previews/apex-orbit.png) | ![](previews/apex-orbit-aod.png) |

## Install on the watch

1. Zepp app: Profile → About → tap the Zepp logo until developer mode turns on.
2. Zepp app: Profile → your GTR 3 → Developer Mode → **Scan**.
3. Scan the face's QR code in `install/` (for Apex Orbit: `install/apex-orbit-gtr3.qr.png`).

## Build

```bash
npm i -g @zeppos/zeus-cli
python3 tools/make_orbit_assets.py apex-orbit   # draws the images and previews
cd apex-orbit && zeus build                     # the .zab lands in dist/
```

`install/*.zip` is the single-device package from the `.zab`, the file the Zepp app downloads.

## Credits

Digits use the [Inter](https://rsms.me/inter/) typeface (SIL Open Font License 1.1).
