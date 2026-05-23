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


def test_sobel_angle_uniform_vertical_edge():
    """A clean vertical edge: gradient is horizontal (angle ~0° in [0,180))."""
    img = np.zeros((10, 10), dtype=np.uint8)
    img[:, 5:] = 255
    _, angle = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    # Strongest cells straddle x=5; angle should be near 0 (or near 180, but mod 180 → 0)
    # Find the cell with max mag
    mag, ang = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    # Both cells contain the edge; their reported angle should be ~0° (horizontal gradient)
    assert ang[0, 0] < 5.0 or ang[0, 0] > 175.0


def test_sobel_angle_uniform_horizontal_edge():
    """A clean horizontal edge: gradient is vertical (angle ~90°)."""
    img = np.zeros((10, 10), dtype=np.uint8)
    img[5:, :] = 255
    _, ang = sobel_per_cell(img, cell_w=5, cell_h=5, W=2, H=2)
    assert 85.0 < ang[0, 0] < 95.0


def test_sobel_angle_circular_mean_handles_wraparound():
    """Two pixels with opposite signs of gradient direction (both nearly horizontal,
    one at angle 1°, one at 179°) average to ~0°, not ~90°."""
    # Construct a 4x4 grayscale region where two strong gradient pixels lie
    # at nearly-opposite raw angles but represent the same axial direction.
    # Use a vertical edge (yields angle 0° on left pixel and angle 0° on right,
    # but with slight noise we can verify wraparound). For deterministic test,
    # use the circular-mean helper directly.
    from asc_art.algorithm import circular_mean_angle_deg
    import math
    # Two equal-magnitude samples: one at 179°, one at 1°. Circular mean → 0° (mod 180).
    angles_rad = [math.radians(179), math.radians(1)]
    mags = [1.0, 1.0]
    result = circular_mean_angle_deg(angles_rad, mags)
    assert result < 5.0 or result > 175.0


def test_sobel_angle_circular_mean_weighted():
    """Magnitude weighting: a strong 0° vote outweighs a weak 90° vote."""
    from asc_art.algorithm import circular_mean_angle_deg
    import math
    angles_rad = [math.radians(0), math.radians(90)]
    mags = [10.0, 1.0]
    result = circular_mean_angle_deg(angles_rad, mags)
    # Strongly weighted toward 0°
    assert result < 15.0 or result > 165.0


def test_rgb_to_lab_known_values():
    """sRGB(255,0,0) → LAB approx (53.24, 80.09, 67.20). Use loose tolerance."""
    from asc_art.algorithm import rgb_to_lab
    L, a, b = rgb_to_lab(255, 0, 0)
    assert abs(L - 53.24) < 1.0
    assert abs(a - 80.09) < 1.0
    assert abs(b - 67.20) < 1.0


def test_rgb_to_lab_white():
    from asc_art.algorithm import rgb_to_lab
    L, a, b = rgb_to_lab(255, 255, 255)
    assert abs(L - 100.0) < 0.5
    assert abs(a) < 0.5
    assert abs(b) < 0.5


def test_pick_color_palette_perceptual_neighbor():
    """A muted yellow-green should pick the muted palette entry, not pure neon yellow.
    In RGB euclidean this might tie or pick wrong; in LAB the muted entry is closer.
    """
    palette = ["#fcee0a", "#9a9a3a"]  # neon yellow, muted olive
    # RGB (140, 140, 60): a desaturated olive-ish color
    color = pick_color(rgb=(140, 140, 60), mode="palette",
                       foreground="#ffffff", palette=palette)
    assert color == "#9a9a3a"


def test_pick_color_palette_exact_match_still_works():
    palette = ["#ff00ff", "#00ffff", "#fcee0a"]
    color = pick_color(rgb=(252, 238, 10), mode="palette",
                       foreground="#fcee0a", palette=palette)
    assert color == "#fcee0a"
