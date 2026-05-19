# ASC-Art

Convert images and live webcam feeds into themed ASCII art — Matrix, Cyberpunk, and more on the way. Pure algorithm, no ML.

- **Web demo:** _coming soon (deployed via GitHub Pages)_
- **Python CLI:** `pip install -e python/`

## Quick start

```bash
asc-art photo.jpg -o out.png --theme matrix
```

> **First-time GitHub Pages setup:** In repo Settings → Pages, set Source to "GitHub Actions". The `deploy-web` workflow takes over from there.

See [SPEC.md](SPEC.md) for the algorithm and [docs/superpowers/specs/](docs/superpowers/specs/) for design notes.

## Roadmap

- v1.0 — Matrix + Cyberpunk themes, web + CLI _(this release)_
- v1.1 — Fallout + Witcher 3 themes
- v1.2 — DOOM, Blade Runner, Mass Effect, Apple II

## License

MIT
