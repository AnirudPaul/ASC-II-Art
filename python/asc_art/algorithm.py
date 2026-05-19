"""Core ASC-Art algorithm: luminance + Sobel edge detection."""
from __future__ import annotations


def compute_cell_dims(source_w: int, source_h: int, W: int) -> tuple[int, int, int]:
    """Return (cell_w_px, cell_h_px, H_cells) given source dims and output width W."""
    cell_w = source_w // W
    cell_h = cell_w * 2
    H = source_h // cell_h
    return cell_w, cell_h, H
