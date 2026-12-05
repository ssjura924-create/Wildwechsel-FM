"""Cut official Ralle sheet drawings into transparent animation layers.

This module does not draw a character. It removes the paper-coloured panel
background from the existing locked sheet PNGs and keeps the original pixels
inside the line art. The resulting PNGs are copies of the approved drawings.
"""
from __future__ import annotations

from collections import Counter, deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .config import ASSETS
from .errors import InvalidAssetError

EXPRESSIONS = [
    "neutral", "happy", "laugh", "surprised", "angry",
    "skeptical", "sad", "scared", "thinking",
]
POSES = ["idle", "wave", "thumbs-up", "point", "shrug", "walk", "run", "cheer"]
VISEMES = ["rest", "a", "e", "i", "o", "u", "m", "f", "l"]

# Panel grid in the generated sheets. The inner crop avoids the rounded frame
# and the printed labels, so only the approved drawing remains.
_EXPR_X = [22, 442, 862]
_EXPR_Y = [98, 518, 938]
_POSE_X = [22, 477, 932, 1387]
_POSE_Y = [95, 610]
_MOUTH_X = [235, 655, 1075]
_MOUTH_Y = [305, 755, 1205]


def _head_box(x: int, y: int) -> tuple[int, int, int, int]:
    return (x + 15, y + 8, x + 388, y + 380)


def _pose_box(x: int, y: int) -> tuple[int, int, int, int]:
    return (x + 15, y + 8, x + 388, y + 492)


def _background_colour(rgb: np.ndarray) -> tuple[int, int, int]:
    # The paper panel is the dominant flat colour. Corners may contain the
    # rounded frame or the teal page background, so sample the whole panel.
    pixels = rgb[::4, ::4].reshape(-1, 3)
    counts = Counter(map(tuple, pixels))
    return counts.most_common(1)[0][0]


def cut_panel(image: Image.Image, box: tuple[int, int, int, int], tolerance: int = 8,
              preserve_ellipses: list[tuple[float, float, float, float]] | None = None,
              crop: bool = True) -> Image.Image:
    """Remove the connected paper background from one sheet panel."""
    panel = image.crop(box).convert("RGBA")
    arr = np.asarray(panel).copy()
    h, w = arr.shape[:2]
    bg = np.array(_background_colour(arr[:, :, :3]), dtype=np.int16)
    near = np.abs(arr[:, :, :3].astype(np.int16) - bg).max(axis=2) <= tolerance

    # Flood fill only the connected paper region. Interior cream (muzzle,
    # brow patches) is enclosed by the black line art and stays opaque.
    filled = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))
    # Seed points inside the panel, away from the rounded frame.
    for sx, sy in ((20, 20), (w - 21, 20), (20, h - 21), (w - 21, h - 21),
                   (w // 2, 20), (20, h // 2)):
        if near[sy, sx]:
            queue.append((sx, sy))
    while queue:
        x, y = queue.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or filled[y, x] or not near[y, x]:
            continue
        filled[y, x] = True
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    # The rounded frame can leave a thin paper-coloured strip at the crop
    # edge. Remove paper colours connected to the edge as well. For a pose,
    # a paper pocket can be enclosed by an arm; preserve only the face area
    # and remove paper pockets elsewhere.
    paper = near.copy()
    if preserve_ellipses:
        yy, xx = np.ogrid[:h, :w]
        keep = np.zeros((h, w), dtype=bool)
        for cx, cy, rx, ry in preserve_ellipses:
            keep |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        paper &= ~keep
        strict = np.abs(arr[:, :, :3].astype(np.int16) - bg).max(axis=2) <= 8
        edge_filled = strict & ~keep
        for corner in (arr[0, 0, :3], arr[0, w - 1, :3], arr[h - 1, 0, :3], arr[h - 1, w - 1, :3]):
            frame = np.abs(arr[:, :, :3].astype(np.int16) - corner.astype(np.int16)).max(axis=2) <= 8
            edge_filled |= frame & ~keep
    else:
        edge_filled = np.zeros((h, w), dtype=bool)
    for corner in (arr[0, 0, :3], arr[0, w - 1, :3], arr[h - 1, 0, :3], arr[h - 1, w - 1, :3]):
        paper |= np.abs(arr[:, :, :3].astype(np.int16) - corner.astype(np.int16)).max(axis=2) <= tolerance
    edge_queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        edge_queue.extend(((x, 0), (x, h - 1)))
    for y in range(h):
        edge_queue.extend(((0, y), (w - 1, y)))
    while edge_queue:
        x, y = edge_queue.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or edge_filled[y, x] or not paper[y, x]:
            continue
        edge_filled[y, x] = True
        edge_queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    alpha = np.where(edge_filled, 0, 255).astype(np.uint8)
    alpha_image = Image.fromarray(alpha).filter(ImageFilter.MinFilter(3))
    arr[:, :, 3] = np.asarray(alpha_image)
    result = Image.fromarray(arr, "RGBA")
    bbox = result.getbbox()
    if not bbox:
        raise InvalidAssetError(f"Sheet panel {box} contains no drawing.")
    return result.crop(bbox) if crop else result



def _clean_pose_paper(image: Image.Image) -> Image.Image:
    """Remove leftover paper outside the head area of a pose drawing."""
    arr = np.asarray(image).copy()
    h, w = arr.shape[:2]
    paper = np.abs(arr[:, :, :3].astype(np.int16) - np.array([251, 245, 230], dtype=np.int16)).max(axis=2) <= 8
    paper |= np.abs(arr[:, :, :3].astype(np.int16) - np.array([239, 230, 212], dtype=np.int16)).max(axis=2) <= 8
    yy, xx = np.ogrid[:h, :w]
    keep = ((xx - w / 2) / 92) ** 2 + ((yy - 105) / 112) ** 2 <= 1.0
    arr[:, :, 3] = np.where(paper & ~keep, 0, arr[:, :, 3])
    result = Image.fromarray(arr, "RGBA")
    bbox = result.getbbox()
    return result.crop(bbox) if bbox else result

def _badge_centroid(image: Image.Image) -> tuple[float, float]:
    arr = np.asarray(image.convert("RGBA"))
    r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)
    mask = (r > 180) & (g > 130) & (b < 140) & (arr[:, :, 3] > 200)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return image.width / 2, image.height / 2
    return float(xs.mean()), float(ys.mean())


def _align_head(image: Image.Image, target: tuple[float, float]) -> Image.Image:
    cx, cy = _badge_centroid(image)
    dx, dy = round(target[0] - cx), round(target[1] - cy)
    if abs(dx) <= 1 and abs(dy) <= 1:
        return image
    out = Image.new("RGBA", image.size)
    out.alpha_composite(image, (dx, dy))
    return out


def expression_heads() -> dict[str, Image.Image]:
    sheet_path = ASSETS / "expressions" / "ralle-expressions.png"
    if not sheet_path.is_file():
        raise InvalidAssetError(f"Expression sheet missing: {sheet_path}")
    sheet = Image.open(sheet_path).convert("RGBA")
    heads: dict[str, Image.Image] = {}
    for index, name in enumerate(EXPRESSIONS):
        col, row = index % 3, index // 3
        x, y = _EXPR_X[col], _EXPR_Y[row]
        heads[name] = cut_panel(sheet, _head_box(x, y), crop=False)
    # The sheet's panels have slightly different margins. Align every head on
    # the printed WF badge so face, hat and muzzle sit on the same anchor.
    target = _badge_centroid(heads["neutral"])
    return {name: _align_head(image, target) for name, image in heads.items()}


def pose_drawings() -> dict[str, Image.Image]:
    sheet_path = ASSETS / "poses" / "ralle-poses.png"
    if not sheet_path.is_file():
        raise InvalidAssetError(f"Pose sheet missing: {sheet_path}")
    sheet = Image.open(sheet_path).convert("RGBA")
    poses: dict[str, Image.Image] = {}
    for index, name in enumerate(POSES):
        col, row = index % 4, index // 4
        x, y = _POSE_X[col], _POSE_Y[row]
        poses[name] = _clean_pose_paper(cut_panel(sheet, _pose_box(x, y), preserve_ellipses=[(135, 105, 78, 90), (65, 52, 16, 24), (230, 52, 16, 24)]))
    return poses


def export_derived_assets(target: Path) -> dict[str, Path]:
    """Write transparent heads and poses next to a production."""
    target.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for name, image in expression_heads().items():
        path = target / f"head-{name}.png"
        image.save(path)
        written[f"head:{name}"] = path
    for name, image in pose_drawings().items():
        path = target / f"pose-{name}.png"
        image.save(path)
        written[f"pose:{name}"] = path
    return written

def mouth_shapes() -> dict[str, Image.Image]:
    """Cut only the mouth from the approved viseme sheet.

    The cream muzzle around the mouth is removed. Nose, eyes and head are
    never touched; the returned pixels are the approved mouth drawing.
    """
    sheet_path = ASSETS / "mouth-shapes" / "ralle-visemes.png"
    if not sheet_path.is_file():
        raise InvalidAssetError(f"Viseme sheet missing: {sheet_path}")
    sheet = Image.open(sheet_path).convert("RGBA")
    shapes: dict[str, Image.Image] = {}
    for index, name in enumerate(VISEMES):
        col, row = index % 3, index // 3
        cx, cy = _MOUTH_X[col], _MOUTH_Y[row]
        panel = sheet.crop((cx - 75, cy - 5, cx + 75, cy + 90))
        arr = np.asarray(panel).copy()
        rgb = arr[:, :, :3].astype(np.int16)
        dark = rgb.max(axis=2) < 120
        red = (rgb[:, :, 0] > 115) & ((rgb[:, :, 0] - rgb[:, :, 1]) > 35)
        white = rgb.min(axis=2) > 235
        keep = dark | red | white
        arr[:, :, 3] = np.where(keep, 255, 0)
        image = Image.fromarray(arr, "RGBA")
        bbox = image.getbbox()
        if not bbox:
            raise InvalidAssetError(f"Viseme panel {name} contains no mouth.")
        shapes[name] = image.crop(bbox)
    return shapes


def export_mouth_assets(target: Path) -> dict[str, Path]:
    """Write transparent mouth layers for the approved viseme sheet."""
    target.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for name, image in mouth_shapes().items():
        path = target / f"mouth-{name}.png"
        image.save(path)
        written[name] = path
    return written

