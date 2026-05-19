"""Tests for PNG and SVG rendering."""
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from asc_art.render import render_png


def test_render_png_writes_file(tmp_path, themes_dir):
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    grid = [
        [{"char": "@", "color": "#00ff41"}, {"char": ".", "color": "#00ff41"}],
        [{"char": "#", "color": "#00ff41"}, {"char": " ", "color": "#00ff41"}],
    ]
    out = tmp_path / "out.png"
    render_png(grid, theme, str(out), fx_intensity=0.0)
    assert out.exists()
    img = Image.open(out)
    assert img.size == (2 * 12, 2 * 24)


def test_render_png_background_color_matches_theme(tmp_path, themes_dir):
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    grid = [[{"char": " ", "color": "#00ff41"}]]
    out = tmp_path / "out.png"
    render_png(grid, theme, str(out), fx_intensity=0.0)
    img = Image.open(out).convert("RGB")
    assert img.getpixel((0, 0)) == (0, 0, 0)
