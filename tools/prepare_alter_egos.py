#!/usr/bin/env python3
"""Technische Sichtung der freigegebenen Alter-Ego-Vorlage.

Es werden keine neuen Figuren gezeichnet. Das Skript schneidet lediglich die
sechs vorhandenen Panels aus 05_Cartoon_Alter_Egos.jpg, legt einen technischen
Kontaktbogen an und schreibt eine Maschinenlesbare Liste für die nächste
Produktionsstufe.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "ralle" / "source" / "05_Cartoon_Alter_Egos.jpg"
OUT = ROOT / "productions" / "alter-egos"
SHEET = ROOT / "output" / "kontrolle" / "alter-egos-technisch.jpg"

# Left-to-right panels in the approved sheet; borders included intentionally.
PANELS = (
    (14, 18, 250, 532, "Klassisch"),
    (254, 18, 502, 532, "Forscher"),
    (506, 18, 766, 532, "Mechaniker"),
    (770, 18, 1032, 532, "Disco"),
    (1036, 18, 1294, 532, "Detektiv"),
    (1298, 18, 1530, 532, "Stunt"),
)


def main() -> int:
    if not SOURCE.is_file():
        raise SystemExit(f"Freigegebene Alter-Ego-Vorlage fehlt: {SOURCE}")
    image = Image.open(SOURCE).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    thumbs = []
    rows = []
    for index, (x0, y0, x1, y1, label) in enumerate(PANELS, 1):
        panel = image.crop((x0, y0, x1, y1))
        target = OUT / f"ego-{index:02d}-{label.lower()}.jpg"
        panel.save(target, quality=95)
        thumb = panel.copy()
        thumb.thumbnail((280, 520), Image.Resampling.LANCZOS)
        thumbs.append((label, thumb))
        rows.append({
            "id": f"ego-{index:02d}",
            "label": label,
            "source": str(SOURCE.relative_to(ROOT)),
            "box": [x0, y0, x1, y1],
            "preview": str(target.relative_to(ROOT)),
            "status": "technische Sichtung; kein finales Alter-Ego-Design",
        })
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    contact = Image.new("RGB", (6 * 300, 600), (239, 230, 211))
    draw = ImageDraw.Draw(contact)
    for i, (label, thumb) in enumerate(thumbs):
        x = i * 300 + (300 - thumb.width) // 2
        contact.paste(thumb, (x, 44))
        draw.text((i * 300 + 8, 12), f"{i + 1}  {label}", fill=(40, 25, 18))
    contact.save(SHEET, quality=93)
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    manifest = {
        "id": "alter-egos-technical",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": digest,
        "status": "technische Vorbereitung, keine neuen Designs",
        "approval": "source sheet approved; final alter-ego designs pending",
        "panels": rows,
        "contact_sheet": str(SHEET.relative_to(ROOT)),
        "note": "Sechs vorhandene Panels wurden nur ausgeschnitten und inventarisiert.",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
