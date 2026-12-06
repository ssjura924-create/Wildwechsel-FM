"""Build a reusable 2D cutout rig from the approved Ralle pose sheet.

Only pixels from the locked hand-drawn sheets are used. The script removes
the head, arms, legs and tail from one approved pose to make a body base,
then stores those same parts as transparent layers. No character is redrawn.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ralle_anim.sheets import expression_heads, mouth_shapes, pose_drawings  # noqa: E402
OUT = ROOT / "assets" / "ralle" / "rig2d"
W, H = 720, 1000


def _fit_height(image: Image.Image, height: int) -> Image.Image:
    image = image.convert("RGBA")
    box = image.getbbox()
    if box:
        image = image.crop(box)
    scale = height / max(1, image.height)
    return image.resize((max(1, round(image.width * scale)), height), Image.Resampling.LANCZOS)


def _mask_polygon(points: list[tuple[float, float]]) -> Image.Image:
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def _alpha_minus(image: Image.Image, mask: Image.Image) -> Image.Image:
    arr = np.asarray(image).copy()
    arr[:, :, 3] = np.minimum(arr[:, :, 3], 255 - np.asarray(mask))
    return Image.fromarray(arr, "RGBA")


def _cut_region(source: Image.Image, points: list[tuple[float, float]]) -> Image.Image:
    mask = _mask_polygon(points)
    arr = np.asarray(source).copy()
    arr[:, :, 3] = np.minimum(np.asarray(mask), arr[:, :, 3])
    return Image.fromarray(arr, "RGBA")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    poses = pose_drawings()
    base = _fit_height(poses["3q"], H)
    source = Image.new("RGBA", (W, H))
    source.alpha_composite(base, ((W - base.width) // 2, 0))

    # Arm masks follow the approved down-arm silhouette of pose 3q.
    arm_left = [(W * .07, H * .35), (W * .44, H * .35), (W * .40, H * .70), (W * .16, H * .70)]
    arm_right = [(W * .56, H * .35), (W * .93, H * .35), (W * .84, H * .70), (W * .60, H * .70)]
    arm_mask = _mask_polygon(arm_left)
    arm_mask = Image.fromarray(np.maximum(np.asarray(arm_mask), np.asarray(_mask_polygon(arm_right))), "L")

    body = source.copy()
    alpha = np.asarray(body).copy()
    alpha[: int(H * .36), :, 3] = 0          # head is a separate expression layer
    alpha[int(H * .69):, :, 3] = 0            # legs are separate layers
    alpha[int(H * .47):int(H * .92), : int(W * .33), 3] = 0  # tail
    alpha[:, :, 3] = np.minimum(alpha[:, :, 3], 255 - np.asarray(arm_mask))
    body = Image.fromarray(alpha, "RGBA")

    # Fill the arm sockets with nearby jacket pixels. The arm layer covers the
    # seam; this only prevents the background showing through at the shoulder.
    rgb = np.asarray(body.convert("RGB"))
    filled = cv2.inpaint(rgb, np.asarray(arm_mask), 9, cv2.INPAINT_TELEA)
    body_alpha = np.asarray(body)[:, :, 3].copy()
    source_alpha = np.asarray(source)[:, :, 3]
    body_alpha[(np.asarray(arm_mask) > 0) & (source_alpha > 0)] = 255
    body_alpha[: int(H * .36), :] = 0
    body = Image.fromarray(np.dstack([filled, body_alpha]), "RGBA")
    body.save(OUT / "body.png")

    # Keep full-canvas part layers so every pivot is in one coordinate system.
    _cut_region(source, arm_left).save(OUT / "arm-left.png")
    _cut_region(source, arm_right).save(OUT / "arm-right.png")
    _cut_region(source, [(W * .19, H * .65), (W * .53, H * .65), (W * .53, H), (W * .17, H)]).save(OUT / "leg-left.png")
    _cut_region(source, [(W * .47, H * .65), (W * .82, H * .65), (W * .84, H), (W * .47, H)]).save(OUT / "leg-right.png")
    _cut_region(source, [(0, H * .46), (W * .34, H * .46), (W * .34, H * .92), (0, H * .92)]).save(OUT / "tail.png")

    for name, image in expression_heads().items():
        image = image.convert("RGBA")
        box = image.getbbox()
        if box:
            image = image.crop(box)
        # Drop the printed shoulders below the neck; the body has its own jacket.
        image = image.crop((0, 0, image.width, int(image.height * .84)))
        image = _fit_height(image, int(H * .33))
        canvas = Image.new("RGBA", (W, H))
        canvas.alpha_composite(image, ((W - image.width) // 2, int(H * .03)))
        canvas.save(OUT / f"head-{name}.png")

    for name, image in mouth_shapes().items():
        image.convert("RGBA").save(OUT / f"mouth-{name}.png")

    rig = {
        "version": 1,
        "source": "assets/ralle/source/02_Cartoon_Ansichten_Posen.jpg",
        "canvas": [W, H],
        "pivots": {
            "head": [W * .50, H * .31],
            "arm-left": [W * .28, H * .37],
            "arm-right": [W * .72, H * .37],
            "leg-left": [W * .39, H * .69],
            "leg-right": [W * .61, H * .69],
            "tail": [W * .30, H * .54],
        },
        "mouth_anchor": [.56, .72],
        "mouth_width": .22,
    }
    (OUT / "rig.json").write_text(json.dumps(rig, indent=2) + "\n", encoding="utf-8")

    # Debug still: neutral pose, all parts at rest.
    debug = Image.new("RGBA", (W, H))
    for name in ("body", "tail", "leg-left", "leg-right", "arm-left", "arm-right", "head-neutral"):
        debug.alpha_composite(Image.open(OUT / f"{name}.png").convert("RGBA"))
    debug.convert("RGB").save(OUT / "preview-rig.png")
    print(f"wrote {len(list(OUT.glob('*.png')))} layers to {OUT}")


if __name__ == "__main__":
    main()
