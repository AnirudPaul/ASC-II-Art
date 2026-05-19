"""PNG and SVG rendering for ASC-Art grids."""
from __future__ import annotations

import random
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CELL_W_PX = 12
CELL_H_PX = 24
FONT_PATH = Path(__file__).parent / "fonts" / "JetBrainsMono-Regular.ttf"


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def render_png(
    grid: list[list[dict]],
    theme: dict[str, Any],
    output_path: str,
    fx_intensity: float = 0.6,
) -> None:
    """Render a grid to a PNG file with theme colors and post-FX."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    width_px = cols * CELL_W_PX
    height_px = rows * CELL_H_PX

    bg = _hex_to_rgb(theme["color"]["background"])
    img = Image.new("RGB", (width_px, height_px), bg)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT_PATH), size=CELL_H_PX - 4)

    def _draw_text(target_img: Image.Image) -> None:
        d = ImageDraw.Draw(target_img)
        for y, row in enumerate(grid):
            for x, cell in enumerate(row):
                if cell["char"] == " ":
                    continue
                d.text(
                    (x * CELL_W_PX, y * CELL_H_PX),
                    cell["char"],
                    fill=_hex_to_rgb(cell["color"]),
                    font=font,
                )

    _draw_text(img)

    postfx = theme.get("postfx", {})

    glow_cfg = postfx.get("glow", {})
    if glow_cfg.get("enabled"):
        radius = glow_cfg["radius"] * fx_intensity
        if radius > 0:
            blurred = img.filter(ImageFilter.GaussianBlur(radius=radius))
            intensity = min(1.0, glow_cfg["intensity"] * fx_intensity)
            img = Image.blend(img, blurred, alpha=intensity)
            # Redraw sharp text on top, but keep some bloom visible
            text_only = Image.new("RGB", (width_px, height_px), bg)
            _draw_text(text_only)
            img = Image.blend(img, text_only, alpha=0.5)

    scan_cfg = postfx.get("scanlines", {})
    if scan_cfg.get("enabled"):
        opacity = min(1.0, scan_cfg["opacity"] * fx_intensity)
        spacing = max(2, int(scan_cfg["spacing"]))
        alpha_val = int(255 * opacity)
        overlay = Image.new("RGBA", (width_px, height_px), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        for y in range(0, height_px, spacing):
            odraw.rectangle([0, y, width_px, y], fill=(0, 0, 0, alpha_val))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    chrom_cfg = postfx.get("chromatic_aberration", {})
    if chrom_cfg.get("enabled"):
        offset = max(1, int(chrom_cfg["offset_px"] * fx_intensity))
        r, g, b = img.split()
        r_shift = r.transform(r.size, Image.AFFINE, (1, 0, -offset, 0, 1, 0))
        b_shift = b.transform(b.size, Image.AFFINE, (1, 0, offset, 0, 1, 0))
        img = Image.merge("RGB", (r_shift, g, b_shift))

    vig_cfg = postfx.get("vignette", {})
    if vig_cfg.get("enabled"):
        intensity = vig_cfg["intensity"] * fx_intensity
        cx, cy = width_px / 2, height_px / 2
        max_r = (cx * cx + cy * cy) ** 0.5
        arr = np.asarray(img, dtype=np.float32)
        ys, xs = np.indices((height_px, width_px))
        d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / max_r
        falloff = np.clip(1.0 - d * intensity, 0.0, 1.0)[..., None]
        arr = (arr * falloff).astype(np.uint8)
        img = Image.fromarray(arr)

    grain_cfg = postfx.get("grain", {})
    if grain_cfg.get("enabled"):
        intensity = grain_cfg["intensity"] * fx_intensity
        rng = random.Random(42)
        arr = np.asarray(img, dtype=np.int16)
        noise2d = np.array(
            [rng.randint(-30, 30) for _ in range(width_px * height_px)], dtype=np.int16
        ).reshape(height_px, width_px)
        noise = (noise2d * intensity).astype(np.int16)
        arr = arr + noise[..., None]
        arr = np.clip(arr, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr)

    img.save(output_path, "PNG")


def render_svg(
    grid: list[list[dict]],
    theme: dict[str, Any],
    output_path: str,
    fx_intensity: float = 0.6,
) -> None:
    """Render a grid to a self-contained SVG file."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    width_px = cols * CELL_W_PX
    height_px = rows * CELL_H_PX
    bg = theme["color"]["background"]
    font_size = CELL_H_PX - 4

    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_px}" '
        f'height="{height_px}" viewBox="0 0 {width_px} {height_px}">',
        f'<rect width="100%" height="100%" fill="{bg}"/>',
    ]

    postfx = theme.get("postfx", {})
    glow_cfg = postfx.get("glow", {})
    glow_enabled = glow_cfg.get("enabled") and fx_intensity > 0
    if glow_enabled:
        radius = glow_cfg["radius"] * fx_intensity
        parts.append(
            f'<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
            f'<feGaussianBlur stdDeviation="{radius}" result="b"/>'
            f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/>'
            f'</feMerge></filter></defs>'
        )

    group_attr = ' filter="url(#glow)"' if glow_enabled else ""
    parts.append(
        f'<g font-family="JetBrains Mono, monospace" font-size="{font_size}" '
        f'text-anchor="start" dominant-baseline="hanging"{group_attr}>'
    )

    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell["char"] == " ":
                continue
            char_x = x * CELL_W_PX
            char_y = y * CELL_H_PX
            ch = xml_escape(cell["char"])
            parts.append(
                f'<text x="{char_x}" y="{char_y}" fill="{cell["color"]}">{ch}</text>'
            )
    parts.append("</g>")

    scan_cfg = postfx.get("scanlines", {})
    if scan_cfg.get("enabled") and fx_intensity > 0:
        opacity = scan_cfg["opacity"] * fx_intensity
        spacing = max(2, int(scan_cfg["spacing"]))
        parts.append(
            f'<defs><pattern id="scan" width="1" height="{spacing}" '
            f'patternUnits="userSpaceOnUse">'
            f'<rect width="1" height="1" fill="black" opacity="{opacity}"/>'
            f'</pattern></defs>'
            f'<rect width="100%" height="100%" fill="url(#scan)"/>'
        )

    parts.append("</svg>")
    Path(output_path).write_text("\n".join(parts), encoding="utf-8")
