"""Tests for theme loading and validation."""
import pytest

from asc_art.themes import load_theme, list_themes


def test_load_matrix_theme():
    theme = load_theme("matrix")
    assert theme["id"] == "matrix"
    assert theme["color"]["mode"] == "monochrome"
    assert theme["color"]["foreground"] == "#00ff41"
    assert len(theme["charset"]["ramp"]) >= 4
    assert set(theme["charset"]["edges"].keys()) == {"0", "45", "90", "135"}


def test_load_cyberpunk_theme():
    theme = load_theme("cyberpunk")
    assert theme["id"] == "cyberpunk"
    assert theme["color"]["mode"] == "palette"
    assert len(theme["color"]["palette"]) >= 2


def test_load_unknown_theme_raises():
    with pytest.raises(ValueError, match="Unknown theme"):
        load_theme("nonexistent")


def test_list_themes_returns_v1_themes():
    themes = list_themes()
    assert "matrix" in themes
    assert "cyberpunk" in themes
