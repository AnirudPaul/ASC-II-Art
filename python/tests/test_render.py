"""Tests for PNG and SVG rendering."""
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from asc_art.render import render_png, render_svg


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


def test_render_png_glow_brightens_around_text(tmp_path, themes_dir):
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    grid = [[{"char": "@", "color": "#00ff41"}]]
    out_no_fx = tmp_path / "no_fx.png"
    out_with_fx = tmp_path / "with_fx.png"
    render_png(grid, theme, str(out_no_fx), fx_intensity=0.0)
    render_png(grid, theme, str(out_with_fx), fx_intensity=1.0)
    a = np.array(Image.open(out_no_fx).convert("RGB"))
    b = np.array(Image.open(out_with_fx).convert("RGB"))
    green_a = (a[..., 1] > 30).sum()
    green_b = (b[..., 1] > 30).sum()
    assert green_b > green_a


def test_render_png_scanlines_darkens_alternating_rows(tmp_path, themes_dir):
    theme = {
        "id": "test",
        "name": "test",
        "description": "",
        "charset": {"ramp": "@@@@", "edges": {"0": "-", "45": "/", "90": "|", "135": "\\"}},
        "color": {"mode": "monochrome", "background": "#ffffff",
                  "foreground": "#000000", "palette": None},
        "postfx": {
            "glow": {"enabled": False, "radius": 0, "intensity": 0},
            "scanlines": {"enabled": True, "opacity": 0.5, "spacing": 2},
            "chromatic_aberration": {"enabled": False, "offset_px": 0},
            "vignette": {"enabled": False, "intensity": 0},
            "grain": {"enabled": False, "intensity": 0},
        },
        "frame": {"style": "none"},
        "background_effect": "none",
    }
    grid = [[{"char": " ", "color": "#000000"}] for _ in range(4)]
    out = tmp_path / "scan.png"
    render_png(grid, theme, str(out), fx_intensity=1.0)
    a = np.array(Image.open(out).convert("RGB"))
    row_means = a.mean(axis=(1, 2))
    assert row_means.max() - row_means.min() > 20


def test_render_svg_writes_file_with_text_elements(tmp_path, themes_dir):
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    grid = [
        [{"char": "@", "color": "#00ff41"}, {"char": "#", "color": "#00ff41"}],
    ]
    out = tmp_path / "out.svg"
    render_svg(grid, theme, str(out), fx_intensity=0.0)
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert content.startswith("<?xml")
    assert "<svg" in content
    assert "<text" in content
    assert content.count("<text") == 2


def test_render_svg_skips_space_chars(tmp_path, themes_dir):
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    grid = [
        [{"char": " ", "color": "#00ff41"}, {"char": " ", "color": "#00ff41"}],
        [{"char": "@", "color": "#00ff41"}, {"char": " ", "color": "#00ff41"}],
    ]
    out = tmp_path / "out.svg"
    render_svg(grid, theme, str(out), fx_intensity=0.0)
    content = out.read_text(encoding="utf-8")
    assert content.count("<text") == 1


def test_render_svg_background_in_output(tmp_path, themes_dir):
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    grid = [[{"char": "@", "color": "#00ff41"}]]
    out = tmp_path / "out.svg"
    render_svg(grid, theme, str(out), fx_intensity=0.0)
    content = out.read_text(encoding="utf-8")
    assert "#000000" in content


def test_public_api_imports():
    from asc_art import convert, load_theme, list_themes, render_png, render_svg
    assert callable(convert)
    assert callable(load_theme)
    assert callable(list_themes)
    assert callable(render_png)
    assert callable(render_svg)
