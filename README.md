# ASC-Art

Pure-algorithm ASCII art generator with themed presets. Convert images, run a live-cam ASCII filter, no ML.

![Matrix portrait](samples/renders/matrix-portrait.png)
![Cyberpunk portrait](samples/renders/cyberpunk-portrait.png)

## Features

- **Two themes in v1:** Matrix (green code rain) and Cyberpunk 2077 (neon yellow + chromatic aberration).
- **Two ways to use it:**
  - **Web app:** upload images or run a live camera filter. Deployed on GitHub Pages.
  - **Python CLI:** batch-convert images at any resolution. `pip install -e python/`.
- **Three knobs:** resolution, edge sensitivity, FX intensity. Theme picks character set, palette, post-FX, and frame.
- **Real algorithm:** luminance + Sobel edge detection + per-cell character/color mapping. See [SPEC.md](SPEC.md).
- **PNG + SVG output.** SVG is self-contained and vector-scalable.

## Quick start — Python CLI

```bash
pip install -e python/
asc-art photo.jpg -o out.png --theme matrix
asc-art photo.jpg -o out.svg --theme cyberpunk --fx-intensity 0.8
asc-art photos/ -o ascii_out/ --theme matrix     # batch directory
asc-art --list-themes
```

## Quick start — Web

Visit the live demo (see top of repo for Pages URL) or run locally:

```bash
cd web
npm install
npm run dev
```

> **First-time GitHub Pages setup:** In repo Settings → Pages, set Source to "GitHub Actions". The `deploy-web` workflow takes over from there.

## How it works

See [SPEC.md](SPEC.md) for the full algorithm. In short:

1. Divide the image into a grid of cells (W columns wide × H rows tall).
2. For each cell: average RGB, compute luminance, detect Sobel gradient.
3. If gradient is strong → pick a directional edge character. Otherwise → pick a brightness-ramp character.
4. Pick a color (theme foreground for monochrome themes, nearest palette entry for palette themes).
5. Render to PNG or SVG with theme post-FX layered on top.

Both implementations (Python + JS) are tested against a shared parity corpus in `samples/expected/` — they produce byte-identical ASCII grids.

## Roadmap

- v1.0 _(this release)_ — Matrix + Cyberpunk, web + CLI, PNG + SVG.
- v1.1 — Fallout (Pip-Boy) + Witcher 3 (sepia + runes). Adds scanlines + frames.
- v1.2 — DOOM, Blade Runner, Mass Effect, Apple II.
- v1.3 — Theme remixer UI, share-as-URL.
- v1.4 — Live cam GIF/WebM recording.

## License

MIT. JetBrains Mono font is bundled under the SIL Open Font License v1.1.

## Credits

Inspired by classic ASCII art tools (aalib, jp2a) and the visual identity of the game/film universes the themes evoke.
