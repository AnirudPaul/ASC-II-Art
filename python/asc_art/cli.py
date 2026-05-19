"""Command-line interface for asc-art."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from asc_art.algorithm import convert
from asc_art.render import render_png, render_svg
from asc_art.themes import list_themes, load_theme


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="asc-art",
        description="Convert images to themed ASCII art.",
    )
    p.add_argument("input", nargs="?", help="Input image file or directory.")
    p.add_argument("-o", "--output", help="Output file (.png or .svg) or directory.")
    p.add_argument(
        "--theme", default="matrix", help="Theme id (default: matrix)."
    )
    p.add_argument(
        "-w", "--width", type=int, default=120,
        help="Output width in characters (60-200, default 120).",
    )
    p.add_argument(
        "--edge-sensitivity", type=float, default=0.5,
        help="Edge detection sensitivity 0-1 (default 0.5).",
    )
    p.add_argument(
        "--fx-intensity", type=float, default=0.6,
        help="Post-FX intensity 0-1 (default 0.6).",
    )
    p.add_argument(
        "--list-themes", action="store_true",
        help="List available themes and exit.",
    )
    p.add_argument("--override-charset", help="Use charset from named theme.")
    p.add_argument("--override-palette", help="Use palette from named theme.")
    p.add_argument("--override-postfx", help="Use postfx from named theme.")
    return p


def _load_image_as_array(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def _render_for_extension(
    grid: list[list[dict[str, Any]]],
    theme: dict[str, Any],
    out_path: Path,
    fx_intensity: float,
) -> None:
    ext = out_path.suffix.lower()
    if ext == ".png":
        render_png(grid, theme, str(out_path), fx_intensity=fx_intensity)
    elif ext == ".svg":
        render_svg(grid, theme, str(out_path), fx_intensity=fx_intensity)
    else:
        raise ValueError(f"Unsupported output extension: {ext} (use .png or .svg)")


def _apply_overrides(theme: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    merged = dict(theme)
    if args.override_charset:
        merged["charset"] = load_theme(args.override_charset)["charset"]
    if args.override_palette:
        merged["color"] = {**theme["color"], **load_theme(args.override_palette)["color"]}
    if args.override_postfx:
        merged["postfx"] = load_theme(args.override_postfx)["postfx"]
    return merged


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_themes:
        for t in list_themes():
            print(t)
        return 0

    if not args.input or not args.output:
        parser.error("input and -o/--output are required (unless --list-themes)")

    if not (60 <= args.width <= 200):
        print(f"width must be between 60 and 200, got {args.width}")
        return 2

    in_path = Path(args.input)
    out_path = Path(args.output)
    try:
        theme = _apply_overrides(load_theme(args.theme), args)
    except ValueError as e:
        print(str(e))
        return 2

    if not in_path.exists():
        print(f"Input not found: {in_path}")
        return 1

    if in_path.is_file():
        arr = _load_image_as_array(in_path)
        grid = convert(arr, theme, width=args.width,
                       edge_sensitivity=args.edge_sensitivity)
        _render_for_extension(grid, theme, out_path, args.fx_intensity)
        print(f"Wrote {out_path}")
        return 0

    if in_path.is_dir():
        out_path.mkdir(parents=True, exist_ok=True)
        exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        files = sorted(p for p in in_path.iterdir() if p.suffix.lower() in exts)
        if not files:
            print(f"No images found in {in_path}")
            return 1
        for f in files:
            arr = _load_image_as_array(f)
            grid = convert(arr, theme, width=args.width,
                           edge_sensitivity=args.edge_sensitivity)
            out_file = out_path / (f.stem + ".png")
            _render_for_extension(grid, theme, out_file, args.fx_intensity)
            print(f"Wrote {out_file}")
        return 0

    print(f"Input is neither file nor directory: {in_path}")
    return 1
