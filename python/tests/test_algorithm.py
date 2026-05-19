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
