"""Cut the approved hand-drawn Ralle sheets into animation assets.

No character is drawn or redesigned here. The functions only remove the
paper-coloured panel background and crop the existing line art. The source
sheets live under ``assets/ralle/source`` and are never modified.
"""
from __future__ import annotations

from collections import Counter, deque
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from .config import ASSETS
from .errors import InvalidAssetError

EXPRESSIONS = [
    "neutral", "angry", "skeptical", "laugh", "surprised",
    "smug", "sly", "sad", "thinking",
]
POSES = ["idle", "3q", "side", "back34", "back", "couch", "wave", "run", "point"]
VISEMES = ["rest", "a", "e", "i", "o", "u", "m", "f", "l"]

# Boxes are inside the printed panel borders of 02_Cartoon_Ansichten_Posen.jpg.
_POSE_BOXES = {
    "idle": (14, 12, 300, 430),
    "3q": (312, 12, 600, 430),
    "side": (608, 12, 875, 430),
    "back34": (910, 12, 1198, 430),
    "back": (1208, 12, 1524, 430),
    "couch": (14, 670, 430, 1012),
    "wave": (440, 670, 735, 1012),
    "run": (742, 670, 1130, 1012),
    "point": (1140, 670, 1524, 1012),
}

# Boxes inside 03_Cartoon_Mimik_Mundformen.jpg. The top row holds five heads;
# the bottom row holds seven additional expressions.
_EXPR_BOXES = {
    "neutral": (8, 8, 300, 360),
    "angry": (312, 8, 604, 360),
    "skeptical": (616, 8, 908, 360),
    "laugh": (920, 8, 1212, 360),
    "surprised": (1224, 8, 1528, 360),
    "smug": (8, 790, 220, 1020),
    "sly": (222, 790, 434, 1020),
    "sad": (436, 790, 648, 1020),
    "thinking": (650, 790, 862, 1020),
}

# Nine mouth cells in the third row of the expression sheet.
_MOUTH_X = [85, 255, 425, 595, 765, 935, 1105, 1275, 1445]
_MOUTH_Y = (670, 790)


def _background_colour(rgb: np.ndarray) -> tuple[int, int, int]:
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

    filled = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))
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



def _remove_edge_paper(image: Image.Image, tolerance: int = 35) -> Image.Image:
    """Remove paper-coloured regions connected to the crop edge.

    The source sheets contain small paper pockets around motion lines. This
    only clears background connected to the outside; enclosed cream fur and
    sneaker highlights stay untouched.
    """
    arr = np.asarray(image.convert("RGBA")).copy()
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3].astype(np.int16)
    paper = (rgb.min(axis=2) > 195) & ((rgb.max(axis=2) - rgb.min(axis=2)) < 55)
    seen = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        queue.extend(((x, 0), (x, h - 1)))
    for y in range(h):
        queue.extend(((0, y), (w - 1, y)))
    while queue:
        x, y = queue.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y, x] or not paper[y, x]:
            continue
        seen[y, x] = True
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    arr[:, :, 3] = np.where(seen, 0, arr[:, :, 3])
    # The printed panel border leaves one light-grey row at the top edge.
    arr[0, :, 3] = 0
    result = Image.fromarray(arr, "RGBA")
    bbox = result.getbbox()
    return result.crop(bbox) if bbox else result


def _pad_center(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    out = Image.new("RGBA", size)
    out.alpha_composite(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return out


def _badge_centroid(image: Image.Image) -> tuple[float, float]:
    arr = np.asarray(image.convert("RGBA"))
    r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)
    mask = (r > 180) & (g > 130) & (b < 140) & (arr[:, :, 3] > 200)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return image.width / 2, image.height / 2
    return float(xs.mean()), float(ys.mean())


def expression_heads() -> dict[str, Image.Image]:
    sheet_path = ASSETS / "expressions" / "ralle-expressions.jpg"
    if not sheet_path.is_file():
        raise InvalidAssetError(f"Expression sheet missing: {sheet_path}")
    sheet = Image.open(sheet_path).convert("RGB")
    heads: dict[str, Image.Image] = {}
    canvas = (360, 360)
    for name in EXPRESSIONS:
        image = cut_panel(sheet, _EXPR_BOXES[name], tolerance=10)
        heads[name] = _pad_center(image, canvas)
    return heads


def pose_drawings() -> dict[str, Image.Image]:
    sheet_path = ASSETS / "poses" / "ralle-poses.jpg"
    if not sheet_path.is_file():
        raise InvalidAssetError(f"Pose sheet missing: {sheet_path}")
    sheet = Image.open(sheet_path).convert("RGB")
    poses: dict[str, Image.Image] = {}
    for name in POSES:
        poses[name] = _remove_edge_paper(cut_panel(sheet, _POSE_BOXES[name], tolerance=10))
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
    """Cut only the mouth pixels from the approved nine-mouth row."""
    sheet_path = ASSETS / "mouth-shapes" / "ralle-visemes.jpg"
    if not sheet_path.is_file():
        raise InvalidAssetError(f"Viseme sheet missing: {sheet_path}")
    sheet = Image.open(sheet_path).convert("RGBA")
    shapes: dict[str, Image.Image] = {}
    for index, name in enumerate(VISEMES):
        cx = _MOUTH_X[index]
        panel = sheet.crop((cx - 75, _MOUTH_Y[0], cx + 75, _MOUTH_Y[1]))
        arr = np.asarray(panel).copy()
        rgb = arr[:, :, :3].astype(np.int16)
        dark = rgb.max(axis=2) < 120
        red = (rgb[:, :, 0] > 140) & ((rgb[:, :, 0] - rgb[:, :, 1]) > 60) & ((rgb[:, :, 0] - rgb[:, :, 2]) > 55)
        white = rgb.min(axis=2) > 235
        keep = dark | red | white
        # The nose sits at the top of every cell; keep only the mouth below it.
        keep[:28, :] = False
        # Remove the cream paper that is connected to the cell edge, while
        # keeping enclosed white teeth and highlights.
        paper = (rgb.min(axis=2) > 190) & ((rgb.max(axis=2) - rgb.min(axis=2)) < 55)
        seen = np.zeros_like(paper, dtype=bool)
        queue: deque[tuple[int, int]] = deque()
        h, w = paper.shape
        for x in range(w):
            queue.extend(((x, 0), (x, h - 1)))
        for y in range(h):
            queue.extend(((0, y), (w - 1, y)))
        while queue:
            x, y = queue.popleft()
            if x < 0 or y < 0 or x >= w or y >= h or seen[y, x] or not paper[y, x]:
                continue
            seen[y, x] = True
            queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        keep &= ~seen
        # Keep the mouth outline connected to the red tongue. The wide muzzle
        # curve is a separate component and must not become a mouth sticker.
        _, labels, stats, centroids = cv2.connectedComponentsWithStats(
            (dark | red).astype(np.uint8), connectivity=8)
        red_labels = {int(v) for v in np.unique(labels[red]) if v}
        if red_labels:
            keep = np.isin(labels, list(red_labels))
            # The dark outline is often a separate component from the red
            # tongue. Pull in only small components that touch the tongue's
            # bounding box; the wide muzzle curve stays excluded.
            red_y, red_x = np.nonzero(red)
            rx0, rx1 = int(red_x.min()), int(red_x.max())
            ry0, ry1 = int(red_y.min()), int(red_y.max())
            for label in range(1, labels.max() + 1):
                if label in red_labels:
                    continue
                x, y, w, h, area = (int(v) for v in stats[label])
                near = x <= rx1 + 18 and x + w >= rx0 - 18 and y <= ry1 + 18 and y + h >= ry0 - 18
                if near and area >= 8 and w <= 80 and h <= 80:
                    keep |= labels == label
        else:
            keep = np.zeros_like(red)
            for label in range(1, labels.max() + 1):
                cx, cy = centroids[label]
                if 35 <= cx <= 115 and 20 <= cy <= 100 and stats[label, cv2.CC_STAT_AREA] > 12:
                    keep |= labels == label
        ys, xs = np.nonzero(keep)
        if len(xs):
            x0, x1 = xs.min(), xs.max()
            y0, y1 = ys.min(), ys.max()
            _, wl, _, wc = cv2.connectedComponentsWithStats(white.astype(np.uint8), connectivity=8)
            for label in range(1, wl.max() + 1):
                cx, cy = wc[label]
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    keep |= wl == label
        arr[:, :, 3] = np.where(keep, 255, 0)

        image = Image.fromarray(arr, "RGBA")
        bbox = image.getbbox()
        if not bbox:
            raise InvalidAssetError(f"Viseme panel {name} contains no mouth.")
        image = image.crop(bbox)
        if name == "a":
            # The sheet's A is a narrow tongue crop; widen it slightly so it
            # reads as an open vowel instead of a thin slit.
            image = image.resize((max(36, image.width), max(58, image.height)),
                                 Image.Resampling.LANCZOS)
        shapes[name] = image
    return shapes


def export_mouth_assets(target: Path) -> dict[str, Path]:
    target.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for name, image in mouth_shapes().items():
        path = target / f"mouth-{name}.png"
        image.save(path)
        written[name] = path
    return written
