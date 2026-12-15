# Amazfit watch faces

Original watch faces for the **Amazfit GTR 3** (Zepp OS 1.0, round 454 × 454), built with Zepp's official
`zeus` toolkit. All artwork is drawn by the scripts in `tools/`; no third-party watch-face art is used.

| Face | Preview | Always-on | Shows | Install QR |
|---|---|---|---|---|
| Apex Orbit | ![](previews/apex-orbit.png) | ![](previews/apex-orbit-aod.png) | steps ring, date, heart, steps, battery | `install/apex-orbit-gtr3.qr.png` |
| Confetti | ![](previews/confetti.png) | ![](previews/confetti-aod.png) | cream-over-peach stacked time, the minutes floating over the hours behind a black keyline, soft-edged digits; steps, battery and live heart-rate arcs whose icon rides the value; live weather-condition icon and temperature on a fixed band; active (fat-burn) minutes, sleep hours, stand hours, weekday and date | `install/confetti-gtr3.qr.png` |
| Fruit Pop | ![](previews/fruit-pop.png) | ![](previews/fruit-pop-aod.png) | stacked time, steps and battery arcs, heart, weather, date, fruit bubbles | `install/fruit-pop-gtr3.qr.png` |
| Magenta Sport | ![](previews/magenta-sport.png) | ![](previews/magenta-sport-aod.png) | tall time, step scale, heart, SpO2, weather, calories, battery | `install/magenta-sport-gtr3.qr.png` |
| Petal Rings | ![](previews/petal-rings.png) | ![](previews/petal-rings-aod.png) | steps, calories and battery rings, time, date, distance, heart, steps, calories | `install/petal-rings-gtr3.qr.png` |
| Duo Circles | ![](previews/duo-circles.png) | ![](previews/duo-circles-aod.png) | outlined hour over solid minute, steps, heart, battery circles, date | `install/duo-circles-gtr3.qr.png` |

Previews use sample values (Confetti: 18:19, Thu 18, like its reference photo; the others: 10:08, Mon 15); the
watch shows live data. On Confetti every number and icon is live except the yellow weather band (Zepp OS 1.0 gives watch-face code no temperature range to fill against). On the other faces heart, weather and the decorative arcs are fixed colour bands; steps, calories and battery
arcs fill with progress. Values are drawn straight: Zepp OS 1.0 cannot rotate live text along an arc.

Every digit set is measured against its image box when the faces are built, and the build stops if a glyph would be
cut off.

## Install on the watch

1. Zepp app: Profile → Settings → About → tap the Zepp logo until developer mode turns on.
2. Zepp app: Profile → tap your **Amazfit GTR 3** → scroll to the bottom → **Developer Mode** → tap the scan icon.
3. Show the face's QR code from `install/` on a second screen and scan it.

## Build

```bash
npm i -g @zeppos/zeus-cli
python3 tools/faces.py                          # draws images, previews and code for the five newer faces
python3 tools/make_orbit_assets.py apex-orbit   # Apex Orbit
cd <face> && node ../tools/preview_build.js <dir with node_modules/@zeppos/zeus-cli>   # preview .zab lands in dist/
python3 tools/make_qr.py imcheran22/amazfit-faces main
```

`install/*.zip` is the single-device package from the `.zab`, the file the Zepp app downloads. It must be a **preview** build: a plain `zeus build` makes a store-upload package that the watch refuses after "Transferring". A preview package can be installed for 48 hours after it is built; rebuild and push again after that.

## Credits

Fonts, all under the SIL Open Font License 1.1:
[Inter](https://rsms.me/inter/) (system package), and in `fonts/`
[M PLUS Rounded 1c](https://github.com/coz-m/MPLUS_FONTS) (Confetti's clock and values; `fonts/OFL-MPLUSRounded1c.txt`),
[Fredoka](https://github.com/hafontia/Fredoka-One), static and variable (`fonts/OFL-Fredoka.txt`), and
[Barlow Condensed](https://github.com/jpt/barlow) (`fonts/OFL-BarlowCondensed.txt`).
