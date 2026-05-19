"""Generate the canonical ASCII-grid baseline from the Python implementation.

Run from repo root:  python scripts/generate_parity_baseline.py
This is the parity contract: both Python and JS impls must reproduce these grids.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from asc_art import convert, list_themes, load_theme

REPO = Path(__file__).resolve().parents[1]
INPUT_DIR = REPO / "samples" / "input"
EXPECTED_DIR = REPO / "samples" / "expected"

DEFAULT_WIDTH = 120
DEFAULT_EDGE_SENSITIVITY = 0.5


def main() -> None:
    EXPECTED_DIR.mkdir(parents=True, exist_ok=True)
    for theme_id in list_themes():
        theme = load_theme(theme_id)
        theme_dir = EXPECTED_DIR / theme_id
        theme_dir.mkdir(exist_ok=True)
        for img_path in sorted(INPUT_DIR.iterdir()):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
                continue
            with Image.open(img_path) as im:
                arr = np.asarray(im.convert("RGB"))
            grid = convert(
                arr, theme, width=DEFAULT_WIDTH,
                edge_sensitivity=DEFAULT_EDGE_SENSITIVITY,
            )
            out = theme_dir / f"{img_path.stem}.grid.json"
            with out.open("w", encoding="utf-8") as f:
                json.dump({
                    "theme": theme_id,
                    "source": img_path.name,
                    "width": DEFAULT_WIDTH,
                    "edge_sensitivity": DEFAULT_EDGE_SENSITIVITY,
                    "grid": grid,
                }, f, ensure_ascii=False, indent=2)
            print(f"Wrote {out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
