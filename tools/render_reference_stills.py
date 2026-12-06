#!/usr/bin/env python3
"""Render control stills from the approved hand-drawn Ralle poses.

This tool only composites and moves the approved PNG crops. It never draws a
character and it never exports a video.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ralle_anim.config import ASSETS, PRODUCTIONS  # noqa: E402
from ralle_anim.layers import LayerRig  # noqa: E402


def build_rig() -> tuple[Path, LayerRig]:
    rig_dir = PRODUCTIONS / "ralle-kontrolle" / "layers" / "rig"
    rig_dir.mkdir(parents=True, exist_ok=True)
    base = ASSETS / "reference" / "ralle-front.png"
    shutil.copy2(base, rig_dir / "base.png")
    for name in ("idle", "3q", "side", "run", "wave", "point"):
        source = ASSETS / "poses" / f"pose-{name}.png"
        shutil.copy2(source, rig_dir / f"pose-{name}.png")
    (rig_dir / "rig.json").write_text(
        json.dumps({"canvas": [282, 418], "layers": {"base": {"file": "base.png", "z": 0}}},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return rig_dir, LayerRig.load(rig_dir)


def compose(pose: Image.Image, background: Image.Image) -> Image.Image:
    canvas = background.convert("RGBA")
    bbox = pose.getbbox()
    if bbox:
        pose = pose.crop(bbox)
    scale = min(1000 / max(1, pose.width), 1580 / max(1, pose.height))
    width = max(1, round(pose.width * scale))
    height = max(1, round(pose.height * scale))
    pose = pose.resize((width, height), Image.Resampling.LANCZOS)
    x = (canvas.width - pose.width) // 2
    y = 1835 - pose.height
    # Contact shadow from the drawing's own alpha only.
    alpha = pose.getchannel("A").filter(ImageFilter.GaussianBlur(22))
    shadow = Image.new("RGBA", pose.size, (38, 25, 18, 0))
    shadow.putalpha(alpha.point(lambda value: int(value * 0.24)))
    shadow = shadow.resize((max(1, pose.width + 90), max(1, pose.height // 9)), Image.Resampling.LANCZOS)
    canvas.alpha_composite(shadow, ((canvas.width - shadow.width) // 2, y + pose.height - shadow.height // 2))
    canvas.alpha_composite(pose, (x, y))
    return canvas.convert("RGB")


def main() -> int:
    background = Image.open(ASSETS / "backgrounds" / "neutral-paper.png").convert("RGBA")
    _, rig = build_rig()
    out = ROOT / "output" / "kontrolle"
    out.mkdir(parents=True, exist_ok=True)
    for pose in ("idle", "3q", "side"):
        project = SimpleNamespace(
            gestures=[SimpleNamespace(time=0.0, pose=pose, blend=0.0)],
            expression_cues=[],
            mouth_cues=[],
        )
        image = rig.render_native(project, 0.0, close=False)
        compose(image, background).save(out / f"ralle-{pose}.jpg", quality=94)
        print(out / f"ralle-{pose}.jpg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
