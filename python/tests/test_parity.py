"""Cross-implementation parity tests.

Both Python and JS implementations must reproduce the canonical ASCII grids
in samples/expected/. This file tests the Python side.
"""
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from asc_art import convert, load_theme


def _collect_cases() -> list[tuple[str, str]]:
    repo = Path(__file__).resolve().parents[2]
    expected = repo / "samples" / "expected"
    cases = []
    for theme_dir in sorted(expected.iterdir()):
        for grid_file in sorted(theme_dir.glob("*.grid.json")):
            cases.append((theme_dir.name, grid_file.name))
    return cases


@pytest.mark.parametrize("theme_id,grid_filename", _collect_cases())
def test_python_reproduces_baseline(theme_id, grid_filename, samples_dir):
    expected_path = samples_dir / "expected" / theme_id / grid_filename
    expected = json.loads(expected_path.read_text(encoding="utf-8"))

    img_path = samples_dir / "input" / expected["source"]
    with Image.open(img_path) as im:
        arr = np.asarray(im.convert("RGB"))

    theme = load_theme(theme_id)
    grid = convert(
        arr, theme,
        width=expected["width"],
        edge_sensitivity=expected["edge_sensitivity"],
    )

    assert grid == expected["grid"], (
        f"Python output diverged from baseline for "
        f"{theme_id}/{grid_filename}"
    )
