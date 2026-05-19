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
