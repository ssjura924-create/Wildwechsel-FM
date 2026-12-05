#!/usr/bin/env python3
"""Validate the approved hand-drawn Ralle library.

Checks the client approval hashes, the derived manifest and the active files.
It never regenerates or alters the drawings.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "ralle"

SOURCES = [
    "01_Cartoon_Original.jpg",
    "02_Cartoon_Ansichten_Posen.jpg",
    "03_Cartoon_Mimik_Mundformen.jpg",
    "04_Cartoon_Animation.jpg",
    "05_Cartoon_Alter_Egos.jpg",
    "06_Cartoon_Couchszene.jpg",
    "10_Referenztafel.jpg",
    "00_BITTE_ZUERST_LESEN.txt",
]
ACTIVE = [
    "reference/ralle-front.png",
    "poses/ralle-poses.jpg",
    "expressions/ralle-expressions.jpg",
    "mouth-shapes/ralle-visemes.jpg",
    "backgrounds/neutral-paper.png",
    "backgrounds/couch-scene.jpg",
]
POSES = ["idle", "3q", "side", "back34", "back", "couch", "wave", "run", "point"]
errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_hashes(record: dict, root: Path, label: str) -> None:
    for entry in record.get("files", []):
        path = Path(entry["path"])
        if not path.is_absolute():
            path = root / path
        if not path.is_file():
            fail(f"{label}: fehlt {path}")
            continue
        if sha(path) != entry["sha256"]:
            fail(f"{label}: Hash geaendert: {path}")


def main() -> int:
    approval_path = ASSETS / "approval.json"
    manifest_path = ASSETS / "manifest.json"
    spec_path = ASSETS / "character.json"
    for path in (approval_path, manifest_path, spec_path):
        if not path.is_file():
            fail(f"fehlt: {path}")
    if errors:
        print("\n".join(errors))
        return 1

    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if approval.get("cartoon_status") != "approved":
        fail("Cartoon-Ralle ist in approval.json nicht freigegeben.")
    if approval.get("realistic_status") != "not-approved":
        fail("Realistischer Ralle muss separat und nicht freigegeben bleiben.")
    if spec.get("status") != "locked":
        fail("character.json ist nicht gesperrt.")
    if (ASSETS / spec.get("source_of_truth", "missing")).resolve() != (ASSETS / "source/01_Cartoon_Original.jpg").resolve():
        fail("source_of_truth zeigt nicht auf 01_Cartoon_Original.jpg.")

    check_hashes(approval, ROOT, "approval")
    check_hashes(manifest, ASSETS, "manifest")

    for name in SOURCES:
        if not (ASSETS / "source" / name).is_file():
            fail(f"Quelle fehlt: source/{name}")
    for name in ACTIVE:
        path = ASSETS / name
        if not path.is_file():
            fail(f"aktive Datei fehlt: {name}")
    for name in POSES:
        path = ASSETS / "poses" / f"pose-{name}.png"
        if not path.is_file():
            fail(f"Pose fehlt: {path.name}")

    front = ASSETS / "reference" / "ralle-front.png"
    if front.is_file():
        with Image.open(front) as image:
            if image.mode != "RGBA" or image.getbbox() is None:
                fail("ralle-front.png ist nicht transparent geschnitten.")
    old = list((ASSETS / "source").glob("*.svg"))
    if old:
        fail(f"Alte Vektoren liegen noch in der aktiven Bibliothek: {old}")
    if (ASSETS / "source" / "07_Realistisch_Couch_Original.jpg").exists():
        fail("Realistische Datei darf nicht im Cartoon-Quellordner liegen.")

    if errors:
        print("FEHLER:")
        print("\n".join(f"- {item}" for item in errors))
        return 1
    print(f"OK: {len(SOURCES)} freigegebene Quellen, {len(ACTIVE)} aktive Dateien, {len(POSES)} Posen.")
    print("Freigabe: Cartoon approved; realistisch not-approved/separat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
