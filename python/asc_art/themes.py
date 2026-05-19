"""Theme loading and validation."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
THEMES_DIR = REPO_ROOT / "themes"


def list_themes() -> list[str]:
    """Return sorted list of available theme ids."""
    return sorted(p.stem for p in THEMES_DIR.glob("*.json"))


def load_theme(theme_id: str) -> dict[str, Any]:
    """Load a theme by id. Raises ValueError if not found or invalid."""
    path = THEMES_DIR / f"{theme_id}.json"
    if not path.exists():
        available = ", ".join(list_themes())
        raise ValueError(f"Unknown theme '{theme_id}'. Available: {available}")
    with path.open("r", encoding="utf-8") as f:
        theme = json.load(f)
    validate_theme(theme)
    return theme


def validate_theme(theme: dict[str, Any]) -> None:
    """Raise ValueError if theme is missing required fields."""
    required_top = {"id", "name", "description", "charset", "color", "postfx", "frame"}
    missing = required_top - set(theme.keys())
    if missing:
        raise ValueError(f"Theme missing fields: {missing}")
    if len(theme["charset"]["ramp"]) < 4:
        raise ValueError("charset.ramp must have length >= 4")
    if set(theme["charset"]["edges"].keys()) != {"0", "45", "90", "135"}:
        raise ValueError("charset.edges must have exactly keys 0, 45, 90, 135")
    if theme["color"]["mode"] not in ("monochrome", "palette"):
        raise ValueError("color.mode must be 'monochrome' or 'palette'")
    if theme["color"]["mode"] == "palette" and not theme["color"].get("palette"):
        raise ValueError("color.palette is required when mode is 'palette'")
