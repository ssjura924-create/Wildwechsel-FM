"""Paths and small constants for the raster animation studio."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "ralle"
PRODUCTIONS = ROOT / "productions"
OUTPUT = ROOT / "output" / "productions"
FONT_REGULAR = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FONT_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT = FONT_REGULAR

ASPECTS = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
}

FPS = 24
MAX_DURATION = 60.0


def ensure_dirs() -> None:
    PRODUCTIONS.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
