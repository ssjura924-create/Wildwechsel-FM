#!/usr/bin/env python3
"""Validate the locked Ralle character library.

Checks the canonical spec, required assets, palette and manifest hashes.
Exit code 1 on any problem. Uses only the Python standard library.
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "ralle"

REQUIRED = [
    "character.json",
    "manifest.json",
    "reference/ralle-front.svg",
    "reference/ralle-front.png",
    "reference/ralle-model-sheet.svg",
    "reference/ralle-model-sheet.png",
    "reference/ralle-turnaround.svg",
    "reference/ralle-palette.svg",
    "expressions/ralle-expressions.svg",
    "expressions/ralle-expressions.png",
    "mouth-shapes/ralle-visemes.svg",
    "mouth-shapes/ralle-visemes.png",
    "poses/ralle-poses.svg",
    "poses/ralle-poses.png",
    "outfits/ralle-outfits.svg",
    "outfits/ralle-outfits.png",
    "alter-egos/ralle-alter-egos.svg",
    "alter-egos/ralle-alter-egos.png",
    "backgrounds/radio-studio.svg",
    "backgrounds/city-street.svg",
    "backgrounds/retro-couch-room.svg",
    "backgrounds/night-skyline.svg",
    "backgrounds/forest.svg",
    "prompts/ralle-prompts.md",
]

CANON_KEYS = [
    "face", "fur", "body", "proportions", "ears",
    "eyes", "muzzle", "clothing", "style",
]
PALETTE_KEYS = [
    "ink", "fur_grey", "fur_dark", "cream", "mask", "white", "nose",
    "teal", "purple", "purple_light", "yellow", "denim", "sneaker",
    "mouth", "tongue", "iris",
]

errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"FAIL  {msg}")


def ok(msg: str) -> None:
    print(f"OK    {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def png_info(path: Path) -> tuple[int, int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    color_type = data[25]
    return width, height, color_type


def main() -> int:
    spec_path = ASSETS / "character.json"
    if not spec_path.is_file():
        fail("character.json fehlt")
        return 1
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    if spec.get("status") != "locked":
        fail("character.json: status muss 'locked' sein")
    else:
        ok("Status locked")

    if not spec.get("change_control"):
        fail("character.json: change_control fehlt")
    canon = spec.get("canon", {})
    missing = [k for k in CANON_KEYS if not canon.get(k)]
    if missing:
        fail(f"canon fehlt: {', '.join(missing)}")
    else:
        ok("Alle 9 Kanon-Merkmale definiert")

    palette = spec.get("palette", {})
    missing = [k for k in PALETTE_KEYS if not palette.get(k)]
    if missing:
        fail(f"palette fehlt: {', '.join(missing)}")
    else:
        ok("Palette vollstaendig")

    prompt = spec.get("prompt", {})
    if not prompt.get("positive") or not prompt.get("negative"):
        fail("prompt.positive/negative fehlt")
    if len(prompt.get("consistency_tokens", [])) < 5:
        fail("mindestens 5 consistency_tokens erforderlich")
    if not spec.get("alter_egos"):
        fail("alter_egos fehlt")
    else:
        ok(f"{len(spec['alter_egos'])} Alter-Egos definiert")

    for rel in REQUIRED:
        path = ASSETS / rel
        if not path.is_file() or path.stat().st_size == 0:
            fail(f"Pflichtdatei fehlt oder ist leer: {rel}")
    if not any(e.startswith("Pflichtdatei") for e in errors):
        ok(f"{len(REQUIRED)} Pflichtdateien vorhanden")

    front = ASSETS / "reference/ralle-front.png"
    if front.is_file():
        w, h, ct = png_info(front)
        if ct != 6:
            fail(f"ralle-front.png hat keinen Alpha-Kanal (color_type={ct})")
        elif (w, h) != (860, 1100):
            fail(f"ralle-front.png unerwartete Groesse {w}x{h}")
        else:
            ok(f"Hero-PNG {w}x{h} RGBA")

    manifest_path = ASSETS / "manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = manifest.get("files", [])
        if not files:
            fail("manifest.json enthaelt keine Dateien")
        for entry in files:
            path = ASSETS / entry["path"]
            if not path.is_file():
                fail(f"Manifest-Datei fehlt: {entry['path']}")
            elif sha256(path) != entry["sha256"]:
                fail(f"Hash veraltet: {entry['path']} (tools/ralle_library.py ausfuehren)")
        if files and not any(e.startswith("Hash veraltet") for e in errors):
            ok(f"{len(files)} Manifest-Hashes stimmen")

    # Core colours must be present in the generated SVG.
    svg = (ASSETS / "reference/ralle-front.svg").read_text(encoding="utf-8")
    for key in ("teal", "purple", "yellow", "fur_grey", "mask"):
        if palette[key].upper() not in svg.upper():
            fail(f"Farbe {key} ({palette[key]}) fehlt im Hero-SVG")
    if not any(e.startswith("Farbe ") for e in errors):
        ok("Kernfarben im Hero-SVG")

    if errors:
        print(f"\n{len(errors)} Fehler gefunden.")
        return 1
    print("\nRalle-Bibliothek ist konsistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())