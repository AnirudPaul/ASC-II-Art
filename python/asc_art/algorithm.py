"""Core ASC-Art algorithm: luminance + Sobel edge detection."""
from __future__ import annotations

import numpy as np


def compute_cell_dims(source_w: int, source_h: int, W: int) -> tuple[int, int, int]:
    """Return (cell_w_px, cell_h_px, H_cells) given source dims and output width W."""
    cell_w = source_w // W
    cell_h = cell_w * 2
    H = source_h // cell_h
    return cell_w, cell_h, H


def cell_luminance_and_color(
    img: np.ndarray, cell_w: int, cell_h: int, W: int, H: int
) -> tuple[np.ndarray, np.ndarray]:
    """Compute per-cell mean RGB and luminance.

    Returns (lum, color) where lum is (H, W) uint8 and color is (H, W, 3) uint8.
    Uses ITU-R BT.601: L = 0.299*R + 0.587*G + 0.114*B.
    """
    cropped = img[: H * cell_h, : W * cell_w]
    reshaped = cropped.reshape(H, cell_h, W, cell_w, 3)
    color = reshaped.mean(axis=(1, 3)).astype(np.uint8)
    lum = (
        0.299 * color[..., 0] + 0.587 * color[..., 1] + 0.114 * color[..., 2]
    ).astype(np.uint8)
    return lum, color
