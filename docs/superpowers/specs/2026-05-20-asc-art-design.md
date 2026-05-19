# ASC-Art — Design Spec

**Date:** 2026-05-20
**Status:** Approved, ready for planning

## Overview

ASC-Art is a themed ASCII-art generator. It converts still images and a live webcam feed into stylized ASCII art evoking the visual identity of well-known game/film universes (Matrix, Cyberpunk 2077, Fallout, Witcher 3, etc). The project is a pure-algorithm implementation — no machine learning. It ships as a monorepo containing two parallel implementations of the same algorithm: a Python CLI/library and a JavaScript web app deployable to GitHub Pages.

## Goals

- Convert any image to themed ASCII art with high visual quality.
- Run a real-time ASCII filter on the user's webcam feed in the browser, with a snapshot mode for higher resolution captures.
- Ship two themes in v1 (Matrix, Cyberpunk) with a clean theme schema so adding new themes is a data-only change.
- Be a strong portfolio project: clean code, a published algorithm spec, two implementations proving the spec, and a live demo on GitHub Pages.

## Non-Goals

- Any use of ML, neural networks, or pre-trained models.
- A hosted backend service. Both implementations are self-contained / static.
- Video file conversion or GIF/WebM recording in v1 (roadmap item).
- Mobile-first design. Desktop browsers are primary; mobile may work but is not a v1 target.

## Architecture

### Repo Layout

```
asc-art/                       (single GitHub repo)
├── README.md                  Project intro, demo links, install instructions
├── SPEC.md                    Algorithm spec — luminance formula, edge kernel,
│                              char-mapping rules, theme schema. Source of truth.
├── LICENSE                    MIT
├── samples/
│   ├── input/                 Test images: portrait, landscape, edge cases
│   └── expected/
│       └── <theme>/<image>.grid.json   Canonical ASCII grid per (image, theme)
├── themes/
│   ├── matrix.json
│   └── cyberpunk.json
├── python/
│   ├── pyproject.toml
│   ├── asc_art/
│   │   ├── __init__.py        Library API
│   │   ├── algorithm.py       Luminance + Sobel core
│   │   ├── themes.py          Theme loading + validation
│   │   ├── render.py          PNG/SVG output
│   │   └── cli.py             argparse entry point
│   └── tests/
│       ├── test_algorithm.py
│       ├── test_themes.py
│       ├── test_render.py
│       └── test_parity.py     Reads samples/expected/, asserts match
└── web/
    ├── index.html
    ├── package.json           Vite
    ├── vite.config.js
    ├── src/
    │   ├── main.js            UI, mode toggle, camera, file upload
    │   ├── algorithm.js       Same math as algorithm.py
    │   ├── themes.js          Loads themes/*.json (build-step copy)
    │   ├── render.js          Canvas → PNG, SVG string builder
    │   └── ui/                Theme picker, sliders, canvas component
    └── test/
        └── parity.test.js     Vitest, reads samples/expected/
```

### Source of Truth

`SPEC.md` and `themes/*.json` are authoritative. The two implementations must conform. A parity test corpus (`samples/expected/`) verifies them against each other.

### Algorithm

The conversion is a six-step pipeline. Same in both implementations.

**1. Determine cell grid.**
User picks output width `W` in chars (60–200, default 120). A char cell is approximately 0.5 wide by 1.0 tall in monospace fonts, so:
- `cell_W_px = source_width / W`
- `cell_H_px = cell_W_px * 2`
- `H = floor(source_height / cell_H_px)`

Output grid is `W` cells wide by `H` cells tall. Remainder pixels at the right/bottom edges that don't fit into a full cell are ignored (cropped). All cells contain exactly `cell_W_px × cell_H_px` source pixels.

**2. Per-cell luminance.**
For each cell, compute the average RGB of the pixels inside it and convert to luminance using ITU-R BT.601:
`L = 0.299·R + 0.587·G + 0.114·B`, giving `L ∈ [0, 255]`.
Also retain the cell's average RGB for color mapping in step 5.

**3. Sobel edge detection.**
Run a 3×3 Sobel filter on a grayscale copy of the *source image* (before cell aggregation) to compute `Gx` and `Gy` per source pixel. Aggregate per cell by taking the maximum magnitude `G = √(Gx² + Gy²)` and its angle `θ = atan2(Gy, Gx)` of the strongest gradient in that cell.

If `G > edge_threshold`, the cell is an "edge cell". The threshold is derived from the user's "edge sensitivity" slider:
- `base_threshold = 80` (on the Sobel magnitude scale, where pixel values are 0–255).
- `edge_threshold = base_threshold × (1 - slider_value)`. Slider = 0 → threshold 80 (few edges, only strong ones). Slider = 1 → threshold 0 (every cell is an edge). Default slider = 0.5 → threshold 40.

**4. Pick a character.**
- Edge cell? Normalize `θ` to `[0°, 180°)` (gradient direction is symmetric — a vertical edge looks the same whether the gradient points left or right). Then pick from the theme's `charset.edges` by bucket:
  - `θ ∈ [0°, 22.5°) ∪ [157.5°, 180°)` → `edges["0"]` (horizontal edge → `—`-like char)
  - `θ ∈ [22.5°, 67.5°)` → `edges["45"]` (`/`-like char)
  - `θ ∈ [67.5°, 112.5°)` → `edges["90"]` (`|`-like char)
  - `θ ∈ [112.5°, 157.5°)` → `edges["135"]` (`\`-like char)
- Non-edge cell? Pick from the theme's brightness ramp:
  - `index = floor(L / 256 × len(ramp))`, clamped to `[0, len(ramp) - 1]`
  - `char = ramp[index]`

**5. Pick a color.**
Depends on theme `color.mode`:
- `"monochrome"`: char color is exactly `color.foreground`. (The brightness ramp from step 4 already handles intensity gradation through character density; modulating color too produces muddy output.)
- `"palette"`: snap the cell's average RGB to the nearest color in `color.palette` (Euclidean distance in RGB space).

**6. Output grid.**
A 2D array of `{char: string, color: "#rrggbb"}` cells of size `H × W`. This is the canonical intermediate representation and what the parity tests compare.

Rendering to PNG/SVG happens afterward.

### Theme Schema

Each theme is a JSON file in `/themes/`. Schema:

```json
{
  "id": "matrix",
  "name": "Matrix",
  "description": "Green-on-black, code-rain glyphs",

  "charset": {
    "ramp": " .:ｦｱｲｳﾈﾐ▓█",
    "edges": { "0": "ー", "45": "／", "90": "｜", "135": "＼" }
  },

  "color": {
    "mode": "monochrome",
    "background": "#000000",
    "foreground": "#00ff41",
    "palette": null
  },

  "postfx": {
    "glow": { "enabled": true, "radius": 4, "intensity": 0.8 },
    "scanlines": { "enabled": false, "opacity": 0.25, "spacing": 3 },
    "chromatic_aberration": { "enabled": false, "offset_px": 2 },
    "vignette": { "enabled": false, "intensity": 0.5 },
    "grain": { "enabled": false, "intensity": 0.1 }
  },

  "frame": {
    "style": "none"
  },

  "background_effect": "code_rain"
}
```

Fields:
- `id`: lowercase slug, must match filename.
- `name`, `description`: human-readable.
- `charset.ramp`: characters ordered sparse → dense for luminance mapping. Length ≥ 4.
- `charset.edges`: required keys `"0"`, `"45"`, `"90"`, `"135"`.
- `color.mode`: `"monochrome"` or `"palette"`.
- `color.foreground`/`color.background`: required for both modes.
- `color.palette`: array of hex colors (required if mode = `"palette"`, else `null`).
- `postfx.*`: each FX block has `enabled` plus its own params. All FX intensities scale by the user's "FX intensity" slider at runtime.
- `frame.style`: `"none"` in v1; named styles like `"pip_boy"`, `"witcher_ornate"` come in later versions.
- `background_effect`: optional decorative effect drawn behind the ASCII (e.g. Matrix code rain). May be `"none"`.

### User Controls (web app)

Three sliders, on top of theme presets:
1. **Resolution** — output width `W` in chars, range `[60, 200]`, default `120`.
2. **Edge sensitivity** — `[0, 1]`, default `0.5`. Maps to `edge_threshold` as described above.
3. **FX intensity** — `[0, 1]`, default `0.6`. Multiplies the strength of all post-FX (glow radius, scanline opacity, aberration offset, etc).

Theme part overrides (e.g. "Matrix charset + Cyberpunk palette") are applied by deep-merging the user's overrides over the selected preset's JSON before rendering. UI exposure of this is a v1.3 stretch feature; the runtime supports it from day one.

### Web App

Single-page application built with **Vite**.

**Layout:**
- Header with mode toggle (`[Upload]` / `[Live Cam]`).
- Main output `<canvas>` (the ASCII rendering).
- Side panel: theme picker, 3 sliders, action buttons (Snapshot in cam mode; Save PNG, Save SVG always).

**Upload mode:**
- Drag-drop or click-to-select.
- Image is read via `FileReader`, drawn to an offscreen canvas.
- Algorithm runs, output canvas updates.
- Slider changes re-render instantly using cached source pixels (no re-decode).

**Live Cam mode:**
- Requests permission via `navigator.mediaDevices.getUserMedia({video: true})`.
- Each `requestAnimationFrame` tick: webcam → offscreen canvas → algorithm → output canvas.
- Target **24 fps** at `W = 120`.
- Snapshot button pauses the stream, re-runs the algorithm at the user's full chosen resolution with no fps cap, then shows the result with Save buttons.

**Performance constraints:**
- Render text to a `<canvas>` (faster than per-cell DOM nodes).
- Single typed-array pass for luminance + Sobel; no `getImageData` per cell.
- Offscreen canvas for source pixel access; on-screen canvas only for the ASCII output.

**Deployment:**
- GitHub Action on push to `main` builds with Vite and publishes `web/dist/` to the `gh-pages` branch.
- Live URL: `<username>.github.io/asc-art`.

### Python CLI & Library

Installable via `pip install asc-art` (eventual publishing) or `pip install -e python/` for dev.

**CLI:**

```bash
asc-art INPUT -o OUTPUT [options]

  -o, --output PATH          Output path. Format inferred from extension (.png or .svg).
      --theme NAME           Theme id (e.g. "matrix"). Default: "matrix".
  -w, --width INT            Output width in characters. 60–200. Default 120.
      --edge-sensitivity F   0–1. Default 0.5.
      --fx-intensity F       0–1. Default 0.6.
      --list-themes          Print available themes and exit.
      --override-palette N   Use palette from theme N while keeping other parts.
      --override-charset N   Use charset from theme N.
      --override-postfx N    Use postfx config from theme N.

INPUT may be a single image file or a directory; OUTPUT must match
(single file or directory). Supported inputs: JPG, PNG, BMP, WEBP.
```

**Library API:**

```python
from asc_art import convert, load_theme, render_png, render_svg

theme = load_theme("matrix")
grid = convert("photo.jpg", theme,
               width=120, edge_sensitivity=0.5)
# grid: List[List[Cell]] where Cell = {"char": str, "color": str}

render_png(grid, theme, "out.png", fx_intensity=0.6)
render_svg(grid, theme, "out.svg", fx_intensity=0.6)
```

**Dependencies:** `numpy` (pixel math), `Pillow` (image I/O + PNG output). No OpenCV. SVG output is string-built, zero deps. `pytest` for tests only.

### Output Rendering

**PNG (rasterized, theme-baked):**
- Bundled font: **JetBrains Mono Regular** (SIL OFL license). Distributed inside the Python package and embedded as base64 in `web/src/render.js`.
- Default cell pixel size: `12 × 24`. W=120 → output ~1440px wide.
- Pipeline: render text layer → apply post-FX (glow = gaussian blur composited additively, scanlines = horizontal line overlay, chromatic aberration = R/B channel offset, vignette = radial mask, grain = noise overlay) → composite frame (if any).
- EXIF metadata stores `theme`, `width`, `edge_sensitivity`, `fx_intensity` so any output is reproducible.

**SVG (vector):**
- One `<text>` element per cell at `(x · cellW, y · cellH)`, with `font-family: 'JetBrains Mono', monospace` and `fill` set to the cell color.
- Glow: `<filter><feGaussianBlur>` applied to the text group.
- Scanlines/grain: overlay `<rect>` with a `<pattern>` fill.
- Chromatic aberration: three text layers offset by `±offset_px` along the X axis, each colored to one of the R/G/B channels.
- Font is subset-embedded as base64 inside `<defs>` — SVG is fully self-contained, no external font fetches.

### Testing & Parity

The shared `samples/expected/<theme>/<image>.grid.json` files are the cross-implementation contract. Each contains the canonical 2D ASCII grid for that (image, theme, default-parameters) combination.

- **Python parity test** (`pytest`): reads each `samples/expected/...grid.json`, runs `convert()` on the corresponding `samples/input/` image with the same theme + defaults, asserts string equality.
- **JS parity test** (Vitest, `node` env): same logic in JavaScript.
- Both must pass before merging. If they ever disagree, the disagreement *is* the bug.

**Edge cases tested:**
- 1×1 source image.
- Fully black and fully white images.
- Transparent PNGs (alpha < 50% treated as background color).
- Grayscale-only source.
- Very wide (10:1) and very tall (1:10) aspect ratios.
- A property test asserts every theme JSON in `/themes/` loads, validates, and renders against a small sample image without error.

PNG and SVG outputs are **not** pixel/byte-compared across implementations — font rendering differs across OSes. The intermediate grid match is the parity guarantee.

### Build & Release

- **Python:** `python -m build` produces a wheel; eventually published to PyPI.
- **Web:** `npm run build` in `web/`; GitHub Action deploys `dist/` to `gh-pages` branch.
- **Versioning:** Semantic versioning. v1.0 covers everything described in this spec.

## Roadmap

- **v1.0 (this spec):** Matrix + Cyberpunk themes. Upload + Live Cam web app. CLI for image files and directories. PNG + SVG export. Three sliders. Parity corpus.
- **v1.1:** Fallout + Witcher 3 themes. Introduces scanlines and `frame.style` rendering.
- **v1.2:** DOOM, Blade Runner, Mass Effect, Apple II themes.
- **v1.3 (stretch):** UI for theme remixer (charset from one + palette from another + FX from a third). Share-as-URL (settings encoded in query string).
- **v1.4 (stretch):** GIF/WebM recording from live cam.

## Risks & Open Questions

- **Live cam fps at high W:** at `W = 200` on lower-end laptops we may not hit 24 fps. Mitigation: clamp the live-preview width to a max (e.g. 150) and only honor the user's full chosen width on snapshot.
- **Font availability on user systems for SVG:** Mitigated by embedding the font as base64. Adds ~80 KB per SVG but guarantees consistency.
- **Camera permissions UX:** users sometimes deny by reflex. Show a clear permission-rationale message and a manual file-upload fallback if permission is denied.
- **Mobile Safari camera quirks:** known issues with `getUserMedia` orientation; tracked but not blocking v1.

## Success Criteria

- A user can load the GitHub Pages site and convert a webcam frame to ASCII in under 5 seconds.
- The Python CLI converts a 1080p image to PNG in under 2 seconds on a modern laptop.
- Parity tests pass: both implementations produce byte-identical ASCII grids for every sample.
- README contains at least three sample outputs (one per theme + one user-uploaded) and a link to the live demo.
