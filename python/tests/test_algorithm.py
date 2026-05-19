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
