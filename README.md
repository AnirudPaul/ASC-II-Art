# ASC-II-Art

> Turn any image — or your webcam — into ASCII art, live, in the browser.

**[▶ Live Demo](https://arindam-paul.github.io/ASC-II-Art/)** &nbsp;|&nbsp; Python CLI + Web App &nbsp;|&nbsp; No ML, just maths

---

![Matrix portrait](samples/renders/matrix-portrait.png)
![Cyberpunk portrait](samples/renders/cyberpunk-portrait.png)

---

## Why I built this

I always wondered how those cool ASCII art converters actually work. Turns out most of them are just brightness-to-character lookups — kind of boring. I wanted to do it properly: detect actual *edges* in the image, pick characters by gradient direction (not just brightness), and make it run live on a webcam.

One rabbit hole led to another and I ended up implementing the same algorithm twice — once in Python, once in JavaScript — with a test suite that enforces they produce **byte-identical output** for the same input. That parity contract turned out to be the most interesting engineering challenge of the whole project.

---

## How it works (the interesting parts)

The pipeline runs in six steps per frame:

1. **Cell grid** — output width W means W columns; each cell is roughly square in monospace.
2. **Per-cell luminance** — average RGB, convert with ITU-R BT.601 weights (green counts more than blue, matching human vision).
3. **Sobel edge detection** — 3×3 Sobel kernel on the full-res grayscale image. Per cell, compute a **magnitude-weighted circular mean** of pixel gradient angles. The circular mean part matters: a naïve average of 1° and 179° gives 90° (wrong — both are nearly horizontal). Working in doubled-angle space fixes the wraparound.
4. **Character selection** — edge cell? Pick a directional glyph (`—`, `/`, `|`, `\`) by mean angle. Otherwise, map luminance to a character ramp (sparse → dense).
5. **Colour selection** — monochrome themes use a single foreground colour. Palette themes snap the cell's average RGB to the nearest entry using **CIE76 ΔE** (perceptual distance in LAB colour space — RGB euclidean mispicks neon colours).
6. **Post-FX** — glow, scanlines, chromatic aberration, vignette, grain on top at render time.

Both the Python and JS implementations are independently written and tested against a shared corpus in `samples/expected/`. If they ever disagree, CI fails.

---

## Themes

| Theme | Vibe | Palette |
|---|---|---|
| **Matrix** | Green code rain, katakana glyphs | Monochrome #00ff41 |
| **Cyberpunk 2077** | Neon yellow, CA fringing, scanlines | 9-entry LAB-matched neon palette |

More on the roadmap (Fallout Pip-Boy, Witcher 3, DOOM).

---

## Quick start

**Web — runs in browser:**
```bash
cd web && npm install && npm run dev
# → http://localhost:5173
```
Upload a photo or hit **Live Cam** to run it on your webcam in real time. Three sliders: resolution, edge sensitivity, FX intensity.

**Python CLI:**
```bash
pip install -e python/
asc-art photo.jpg -o out.png --theme matrix
asc-art photo.jpg -o out.svg --theme cyberpunk --fx-intensity 0.8
asc-art photos/   -o out/    --theme matrix       # batch a folder
asc-art --list-themes
```

---

## Project layout

```
python/      asc_art package — core algorithm + CLI
web/         Vite + vanilla JS web app (same algorithm, different runtime)
themes/      JSON theme files (shared by both implementations)
samples/     Input corpus · parity grids · showcase renders
scripts/     Baseline generator — regenerates samples/expected/
```

---

## Tests

```bash
pytest python/tests/    # 65 tests
cd web && npm test       # 41 tests  (includes cross-impl parity)
```

The parity tests in `web/test/parity.test.js` load the Python-generated grids and verify the JS implementation produces identical output — character by character, cell by cell, across all 4 sample images × 2 themes.

---

## Stack

**Python** — NumPy, Pillow, pytest &nbsp;|&nbsp; **Web** — Vanilla JS (ESM), Vite, Vitest, Canvas API, MediaDevices API &nbsp;|&nbsp; **CI/CD** — GitHub Actions (test + deploy to Pages)

---

## Roadmap

- **v1.1** — Fallout (Pip-Boy amber) + Witcher 3 (sepia + runes)
- **v1.2** — DOOM, Blade Runner, Mass Effect
- **v1.3** — Share-as-URL + theme remixer
- **v1.4** — Live cam GIF / WebM recording

---

*MIT licence · JetBrains Mono bundled under SIL OFL v1.1*
