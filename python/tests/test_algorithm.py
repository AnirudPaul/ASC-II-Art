"""Tests for the core algorithm."""
import numpy as np
import pytest

from asc_art.algorithm import compute_cell_dims


def test_cell_dims_square_image_width_100():
    cell_w, cell_h, H = compute_cell_dims(source_w=1000, source_h=1000, W=100)
    assert cell_w == 10
    assert cell_h == 20
    assert H == 50


def test_cell_dims_landscape_image():
    cell_w, cell_h, H = compute_cell_dims(source_w=1920, source_h=1080, W=120)
    assert cell_w == 16
    assert cell_h == 32
    assert H == 33


def test_cell_dims_rounds_down_remainder():
    cell_w, cell_h, H = compute_cell_dims(source_w=1003, source_h=1003, W=100)
    assert cell_w == 10
    assert cell_h == 20
    assert H == 50


def test_cell_dims_minimum_width():
    cell_w, cell_h, H = compute_cell_dims(source_w=600, source_h=400, W=60)
    assert cell_w == 10
    assert cell_h == 20
    assert H == 20


from asc_art.algorithm import cell_luminance_and_color


def test_luminance_solid_white():
    img = np.full((4, 4, 3), 255, dtype=np.uint8)
    lum, color = cell_luminance_and_color(img, cell_w=2, cell_h=2, W=2, H=2)
    assert lum.shape == (2, 2)
    assert color.shape == (2, 2, 3)
    assert np.all(lum == 255)
    assert np.all(color == 255)


def test_luminance_solid_black():
    img = np.zeros((4, 4, 3), dtype=np.uint8)
    lum, color = cell_luminance_and_color(img, cell_w=2, cell_h=2, W=2, H=2)
    assert np.all(lum == 0)


def test_luminance_pure_red_uses_BT601_weights():
    img = np.zeros((2, 2, 3), dtype=np.uint8)
    img[..., 0] = 255
    lum, _ = cell_luminance_and_color(img, cell_w=2, cell_h=2, W=1, H=1)
    assert lum[0, 0] == 76


def test_luminance_pure_green_uses_BT601_weights():
    img = np.zeros((2, 2, 3), dtype=np.uint8)
    img[..., 1] = 255
    lum, _ = cell_luminance_and_color(img, cell_w=2, cell_h=2, W=1, H=1)
    assert lum[0, 0] == 149


def test_luminance_pure_blue_uses_BT601_weights():
    img = np.zeros((2, 2, 3), dtype=np.uint8)
    img[..., 2] = 255
    lum, _ = cell_luminance_and_color(img, cell_w=2, cell_h=2, W=1, H=1)
    assert lum[0, 0] == 29


from asc_art.algorithm import sobel_per_cell


def test_sobel_solid_image_no_edges():
    img = np.full((10, 10), 128, dtype=np.uint8)
    mag, angle = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    assert mag.shape == (2, 2)
    assert angle.shape == (2, 2)
    assert np.all(mag == 0)


def test_sobel_vertical_edge_detects_horizontal_gradient():
    img = np.zeros((10, 10), dtype=np.uint8)
    img[:, 5:] = 255
    mag, angle = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    assert mag.max() > 100


def test_sobel_horizontal_edge_detects_vertical_gradient():
    img = np.zeros((10, 10), dtype=np.uint8)
    img[5:, :] = 255
    mag, angle = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    assert mag.max() > 100


from asc_art.algorithm import pick_char


def test_pick_char_non_edge_dark_to_sparse():
    ramp = " .:#@"  # 5 chars
    char = pick_char(luminance=0, is_edge=False, angle=0, ramp=ramp, edges={})
    assert char == " "


def test_pick_char_non_edge_bright_to_dense():
    ramp = " .:#@"
    char = pick_char(luminance=255, is_edge=False, angle=0, ramp=ramp, edges={})
    assert char == "@"


def test_pick_char_non_edge_mid_to_middle():
    ramp = " .:#@"
    # L=128 → 128/256 * 5 = 2.5 → floor = 2 → ":"
    char = pick_char(luminance=128, is_edge=False, angle=0, ramp=ramp, edges={})
    assert char == ":"


def test_pick_char_edge_zero_bucket():
    edges = {"0": "-", "45": "/", "90": "|", "135": "\\"}
    char = pick_char(luminance=200, is_edge=True, angle=10, ramp="abc", edges=edges)
    assert char == "-"


def test_pick_char_edge_45_bucket():
    edges = {"0": "-", "45": "/", "90": "|", "135": "\\"}
    char = pick_char(luminance=200, is_edge=True, angle=50, ramp="abc", edges=edges)
    assert char == "/"


def test_pick_char_edge_90_bucket():
    edges = {"0": "-", "45": "/", "90": "|", "135": "\\"}
    char = pick_char(luminance=200, is_edge=True, angle=85, ramp="abc", edges=edges)
    assert char == "|"


def test_pick_char_edge_135_bucket():
    edges = {"0": "-", "45": "/", "90": "|", "135": "\\"}
    char = pick_char(luminance=200, is_edge=True, angle=120, ramp="abc", edges=edges)
    assert char == "\\"


def test_pick_char_edge_wraps_above_157_5():
    # Angles in [157.5, 180) belong to "0" bucket
    edges = {"0": "-", "45": "/", "90": "|", "135": "\\"}
    char = pick_char(luminance=200, is_edge=True, angle=170, ramp="abc", edges=edges)
    assert char == "-"


from asc_art.algorithm import pick_color


def test_pick_color_monochrome_returns_foreground():
    color = pick_color(rgb=(50, 50, 50), mode="monochrome",
                       foreground="#00ff41", palette=None)
    assert color == "#00ff41"


def test_pick_color_palette_snaps_to_nearest():
    palette = ["#ff0000", "#00ff00", "#0000ff"]
    # Cell color is dark red-ish → nearest palette entry is red
    color = pick_color(rgb=(200, 30, 30), mode="palette",
                       foreground="#ffffff", palette=palette)
    assert color == "#ff0000"


def test_pick_color_palette_exact_match():
    palette = ["#ff00ff", "#00ffff", "#fcee0a"]
    color = pick_color(rgb=(252, 238, 10), mode="palette",
                       foreground="#fcee0a", palette=palette)
    assert color == "#fcee0a"


def test_pick_color_palette_picks_white_for_bright_neutral():
    palette = ["#000000", "#ffffff", "#fcee0a"]
    color = pick_color(rgb=(240, 240, 240), mode="palette",
                       foreground="#ffffff", palette=palette)
    assert color == "#ffffff"


from asc_art.algorithm import convert


def test_convert_returns_grid_of_correct_shape(themes_dir):
    import json
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    img = np.full((400, 800, 3), 128, dtype=np.uint8)
    grid = convert(img, theme, width=80, edge_sensitivity=0.5)
    # cell_w = 800/80 = 10, cell_h = 20, H = 400/20 = 20
    assert len(grid) == 20  # rows
    assert len(grid[0]) == 80  # cols
    assert all(isinstance(cell["char"], str) for row in grid for cell in row)
    assert all(cell["color"].startswith("#") for row in grid for cell in row)


def test_convert_solid_white_uses_densest_char(themes_dir):
    import json
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    img = np.full((400, 800, 3), 255, dtype=np.uint8)
    grid = convert(img, theme, width=80, edge_sensitivity=0.0)
    # Solid white: no edges, max luminance → densest ramp char
    expected = theme["charset"]["ramp"][-1]
    assert grid[10][40]["char"] == expected


def test_convert_solid_black_uses_sparsest_char(themes_dir):
    import json
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    img = np.zeros((400, 800, 3), dtype=np.uint8)
    grid = convert(img, theme, width=80, edge_sensitivity=0.0)
    expected = theme["charset"]["ramp"][0]
    assert grid[10][40]["char"] == expected


def test_convert_monochrome_theme_all_cells_same_color(themes_dir):
    import json
    theme = json.loads((themes_dir / "matrix.json").read_text(encoding="utf-8"))
    img = np.full((400, 800, 3), 128, dtype=np.uint8)
    grid = convert(img, theme, width=80, edge_sensitivity=0.0)
    expected = theme["color"]["foreground"]
    assert all(cell["color"] == expected for row in grid for cell in row)
