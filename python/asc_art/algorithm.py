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


SOBEL_X = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32)
SOBEL_Y = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float32)


def circular_mean_angle_deg(angles_rad, magnitudes) -> float:
    """Magnitude-weighted circular mean of axial angles, returned in degrees [0, 180).

    Uses doubled-angle space: a line at 179° and a line at 1° both describe
    a nearly-horizontal axis. Doubling brings them close (358° ≈ 2°), so the
    weighted vector sum averages correctly; halving the result recovers the axis.
    """
    import math
    sum_sin = 0.0
    sum_cos = 0.0
    for theta, m in zip(angles_rad, magnitudes):
        sum_sin += m * math.sin(2.0 * theta)
        sum_cos += m * math.cos(2.0 * theta)
    if sum_sin == 0.0 and sum_cos == 0.0:
        return 0.0
    mean_rad = math.atan2(sum_sin, sum_cos) / 2.0
    deg = math.degrees(mean_rad) % 180.0
    return deg


def _convolve2d_same(arr: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Plain 2D convolution with edge-padded borders. Pure numpy, no scipy.

    Edge padding (replicating boundary values) is used so that uniform-color
    regions produce zero gradient — avoiding false edges at image borders.
    """
    kh, kw = kernel.shape
    pad_h, pad_w = kh // 2, kw // 2
    padded = np.pad(arr, ((pad_h, pad_h), (pad_w, pad_w)), mode="edge")
    out = np.zeros_like(arr, dtype=np.float32)
    for i in range(kh):
        for j in range(kw):
            out += kernel[i, j] * padded[i : i + arr.shape[0], j : j + arr.shape[1]]
    return out


def pick_char(
    luminance: int, is_edge: bool, angle: float, ramp: str, edges: dict[str, str]
) -> str:
    """Pick a single character for a cell."""
    if is_edge:
        a = angle % 180.0
        if a < 22.5 or a >= 157.5:
            return edges["0"]
        if a < 67.5:
            return edges["45"]
        if a < 112.5:
            return edges["90"]
        return edges["135"]
    n = len(ramp)
    idx = int(luminance / 256.0 * n)
    idx = max(0, min(n - 1, idx))
    return ramp[idx]


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _srgb_to_linear(c: float) -> float:
    # c in [0, 1]
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


# D65 reference white (CIE 1931)
_XN = 0.95047
_YN = 1.00000
_ZN = 1.08883


def _f_lab(t: float) -> float:
    # CIE LAB nonlinearity
    delta = 6.0 / 29.0
    if t > delta ** 3:
        return t ** (1.0 / 3.0)
    return t / (3.0 * delta * delta) + 4.0 / 29.0


def rgb_to_lab(r: int, g: int, b: int) -> tuple[float, float, float]:
    """Convert 8-bit sRGB to CIE L*a*b* (D65 whitepoint).

    Used for perceptual palette quantization. Matches the JS port bit-for-bit
    for any given integer RGB triple (both sides use IEEE 754 doubles and the
    same formulas)."""
    rl = _srgb_to_linear(r / 255.0)
    gl = _srgb_to_linear(g / 255.0)
    bl = _srgb_to_linear(b / 255.0)
    # sRGB D65 → XYZ
    x = rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375
    y = rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750
    z = rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041
    fx = _f_lab(x / _XN)
    fy = _f_lab(y / _YN)
    fz = _f_lab(z / _ZN)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    bb = 200.0 * (fy - fz)
    return L, a, bb


def pick_color(
    rgb: tuple[int, int, int],
    mode: str,
    foreground: str,
    palette: list[str] | None,
) -> str:
    """Pick a hex color for a cell.

    Palette mode uses perceptual CIE76 ΔE distance in LAB space.
    """
    if mode == "monochrome":
        return foreground
    if mode == "palette":
        if not palette:
            raise ValueError("palette mode requires a non-empty palette")
        target_lab = rgb_to_lab(rgb[0], rgb[1], rgb[2])
        best, best_dist = palette[0], float("inf")
        for entry in palette:
            er, eg, eb = _hex_to_rgb(entry)
            el, ea, ebb = rgb_to_lab(er, eg, eb)
            dl = target_lab[0] - el
            da = target_lab[1] - ea
            db = target_lab[2] - ebb
            d = dl * dl + da * da + db * db
            if d < best_dist:
                best, best_dist = entry, d
        return best
    raise ValueError(f"Unknown color mode: {mode}")


def sobel_per_cell(
    gray: np.ndarray, cell_w: int, cell_h: int, W: int, H: int
) -> tuple[np.ndarray, np.ndarray]:
    """Run Sobel on the source grayscale image, aggregate per cell.

    Returns (magnitude, angle_degrees) each shape (H, W).
    - magnitude: gradient magnitude at the pixel with max magnitude inside the cell
      (used for the edge threshold check).
    - angle: magnitude-weighted circular mean of pixel angles across the cell,
      in degrees in [0, 180). Smoother than the single-pixel angle — reduces
      flicker in live-camera mode and noise-sensitivity in still images.
    """
    gx = _convolve2d_same(gray.astype(np.float32), SOBEL_X)
    gy = _convolve2d_same(gray.astype(np.float32), SOBEL_Y)
    mag_full = np.sqrt(gx * gx + gy * gy)
    # Raw angle in radians, in [-π, π]
    angle_rad_full = np.arctan2(gy, gx)

    cropped_mag = mag_full[: H * cell_h, : W * cell_w]
    cropped_ang = angle_rad_full[: H * cell_h, : W * cell_w]
    mag_blocks = cropped_mag.reshape(H, cell_h, W, cell_w).transpose(0, 2, 1, 3).reshape(H, W, cell_h * cell_w)
    ang_blocks = cropped_ang.reshape(H, cell_h, W, cell_w).transpose(0, 2, 1, 3).reshape(H, W, cell_h * cell_w)

    # max magnitude per cell (for threshold check)
    mag = mag_blocks.max(axis=2)

    # Magnitude-weighted circular mean of doubled angles, vectorized
    doubled = 2.0 * ang_blocks
    sin_sum = (mag_blocks * np.sin(doubled)).sum(axis=2)
    cos_sum = (mag_blocks * np.cos(doubled)).sum(axis=2)
    mean_rad = np.arctan2(sin_sum, cos_sum) / 2.0
    angle = np.mod(np.degrees(mean_rad), 180.0).astype(np.float32)
    # Cells with zero total magnitude: arctan2(0,0)=0 → angle=0, fine (will fail threshold).
    return mag.astype(np.float32), angle


BASE_EDGE_THRESHOLD = 80.0


def convert(
    img: np.ndarray, theme: dict, width: int = 120, edge_sensitivity: float = 0.5
) -> list[list[dict]]:
    """Convert an RGB image array to a 2D grid of {char, color} cells."""
    if img.ndim != 3 or img.shape[2] != 3:
        raise ValueError(f"Expected (H, W, 3) RGB array, got shape {img.shape}")

    source_h, source_w = img.shape[:2]
    cell_w, cell_h, H = compute_cell_dims(source_w, source_h, width)
    if H == 0:
        raise ValueError(f"Image too small for width={width}: yields zero rows")

    lum, color = cell_luminance_and_color(img, cell_w, cell_h, width, H)
    gray = (
        0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    ).astype(np.uint8)
    mag, angle = sobel_per_cell(gray, cell_w, cell_h, width, H)

    edge_threshold = BASE_EDGE_THRESHOLD * (1.0 - edge_sensitivity)
    is_edge = mag > edge_threshold

    ramp = theme["charset"]["ramp"]
    edges = theme["charset"]["edges"]
    color_mode = theme["color"]["mode"]
    foreground = theme["color"]["foreground"]
    palette = theme["color"].get("palette")

    grid: list[list[dict]] = []
    for y in range(H):
        row: list[dict] = []
        for x in range(width):
            ch = pick_char(
                int(lum[y, x]),
                bool(is_edge[y, x]),
                float(angle[y, x]),
                ramp,
                edges,
            )
            col = pick_color(
                tuple(int(c) for c in color[y, x]),
                color_mode,
                foreground,
                palette,
            )
            row.append({"char": ch, "color": col})
        grid.append(row)
    return grid
