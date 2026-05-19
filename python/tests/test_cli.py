"""Tests for the asc-art CLI."""
import pytest

from asc_art.cli import build_parser


def test_parser_basic_args():
    parser = build_parser()
    args = parser.parse_args(["input.jpg", "-o", "out.png"])
    assert args.input == "input.jpg"
    assert args.output == "out.png"
    assert args.theme == "matrix"
    assert args.width == 120
    assert args.edge_sensitivity == 0.5
    assert args.fx_intensity == 0.6


def test_parser_all_options():
    parser = build_parser()
    args = parser.parse_args([
        "in.jpg", "-o", "out.svg", "--theme", "cyberpunk",
        "-w", "80", "--edge-sensitivity", "0.7", "--fx-intensity", "0.3"
    ])
    assert args.theme == "cyberpunk"
    assert args.width == 80
    assert args.edge_sensitivity == 0.7
    assert args.fx_intensity == 0.3


def test_parser_list_themes_flag():
    parser = build_parser()
    args = parser.parse_args(["--list-themes"])
    assert args.list_themes is True


import numpy as np
from PIL import Image

from asc_art.cli import main


def test_cli_converts_jpg_to_png(tmp_path):
    img_path = tmp_path / "test.jpg"
    out_path = tmp_path / "out.png"
    Image.fromarray(
        np.full((200, 400, 3), 128, dtype=np.uint8)
    ).save(img_path, "JPEG")

    rc = main([str(img_path), "-o", str(out_path), "--theme", "matrix", "-w", "80"])
    assert rc == 0
    assert out_path.exists()
    out_img = Image.open(out_path)
    assert out_img.size[0] > 0


def test_cli_converts_to_svg(tmp_path):
    img_path = tmp_path / "test.png"
    out_path = tmp_path / "out.svg"
    Image.fromarray(
        np.full((200, 400, 3), 200, dtype=np.uint8)
    ).save(img_path, "PNG")

    rc = main([str(img_path), "-o", str(out_path), "--theme", "cyberpunk", "-w", "80"])
    assert rc == 0
    assert out_path.exists()
    content = out_path.read_text(encoding="utf-8")
    assert "<svg" in content


def test_cli_batch_directory(tmp_path):
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    for i in range(3):
        Image.fromarray(
            np.full((200, 400, 3), 50 + i * 60, dtype=np.uint8)
        ).save(in_dir / f"img{i}.jpg", "JPEG")

    rc = main([str(in_dir), "-o", str(out_dir), "--theme", "matrix", "-w", "80"])
    assert rc == 0
    assert out_dir.is_dir()
    assert len(list(out_dir.glob("*.png"))) == 3


def test_cli_unknown_theme_exits_nonzero(tmp_path, capsys):
    img_path = tmp_path / "x.png"
    Image.fromarray(np.full((100, 100, 3), 100, dtype=np.uint8)).save(img_path, "PNG")
    out = tmp_path / "out.png"
    rc = main([str(img_path), "-o", str(out), "--theme", "doesnotexist"])
    assert rc != 0
    captured = capsys.readouterr()
    assert "Unknown theme" in captured.out + captured.err


def test_cli_invalid_width_rejected(tmp_path, capsys):
    img_path = tmp_path / "x.png"
    Image.fromarray(np.full((100, 100, 3), 100, dtype=np.uint8)).save(img_path, "PNG")
    out = tmp_path / "out.png"
    rc = main([str(img_path), "-o", str(out), "-w", "5"])
    assert rc != 0
    captured = capsys.readouterr()
    assert "width" in captured.out + captured.err


def test_cli_override_palette_uses_other_theme(tmp_path):
    img_path = tmp_path / "x.png"
    out_path = tmp_path / "out.png"
    Image.fromarray(
        np.full((200, 400, 3), 200, dtype=np.uint8)
    ).save(img_path, "PNG")

    rc = main([
        str(img_path), "-o", str(out_path),
        "--theme", "matrix", "--override-palette", "cyberpunk",
        "-w", "80",
    ])
    assert rc == 0
    assert out_path.exists()
