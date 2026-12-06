"""Seamless character textures for the 2D mesh proof-of-concept.

The character is *one* continuous drawing.  The body comes from the approved
3/4 standing pose; expressions are feathered facial patches taken from the
approved expression sheet.  No limb or body part is cut out and re-assembled,
so the mesh warp never has to hide a joint seam.

The source art is never modified.  Everything here is a derived, cached texture.
"""
from __future__ import annotations

import math
from collections import deque
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .sheets import expression_heads, mouth_shapes, pose_drawings

TEXTURE_HEIGHT = 1200
TARGET_FACE_WIDTH = 594
FACE_BOTTOM = 445
MOUTH_CENTRE = (535, 352)
MOUTH_HEIGHT = 78

EXPRESSIONS = ("neutral", "angry", "sad")


def _alpha_crop(image: Image.Image) -> Image.Image:
    bbox = image.getbbox()
    if not bbox:
        raise ValueError("approved drawing has an empty alpha channel")
    return image.crop(bbox)


def _remove_small_islands(alpha: np.ndarray, minimum: int = 90) -> np.ndarray:
    mask = (alpha > 8).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = np.zeros_like(mask)
    for label in range(1, count):
        if stats[label, cv2.CC_STAT_AREA] >= minimum:
            keep[labels == label] = 1
    return keep.astype(np.uint8) * 255


def clean_rgba(image: Image.Image, minimum_island: int = 90, reink: bool = True) -> Image.Image:
    """Remove paper specks, matte fringes and black halos around the line art."""
    arr = np.asarray(image.convert("RGBA")).copy()
    alpha = _remove_small_islands(arr[:, :, 3], minimum_island)

    # The scanned sheets carry a one-pixel pale fringe outside the ink.
    alpha = np.asarray(Image.fromarray(alpha, "L").filter(ImageFilter.MinFilter(3)))
    alpha = np.asarray(Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(0.65))).copy()
    alpha[alpha < 6] = 0
    arr[:, :, 3] = alpha

    # Bleed colour into the transparent margin.  A bilinear mesh warp samples
    # just outside the silhouette; without this step it would sample black and
    # produce a dark seam around every edge.
    rgb = arr[:, :, :3]
    opaque = arr[:, :, 3] > 0
    for _ in range(2):
        grown = cv2.dilate(rgb, np.ones((3, 3), np.uint8))
        grow_mask = cv2.dilate(opaque.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        rgb[grow_mask & ~opaque] = grown[grow_mask & ~opaque]
        opaque = grow_mask

    # The approved scans have a pale paper rim.  On a dark living-room plate it
    # reads as a cut-out seam, so the outermost two pixels are re-inked.  The
    # line art inside the silhouette is untouched.
    if reink:
        solid = (arr[:, :, 3] > 100).astype(np.uint8)
        inner = cv2.erode(solid, np.ones((3, 3), np.uint8), iterations=2)
        rim = (solid > 0) & (inner == 0)
        rgb[rim] = (20, 13, 18)
        arr[:, :, :3] = rgb
    return Image.fromarray(arr, "RGBA")


def _face_patch(expression: str) -> Image.Image:
    head = _alpha_crop(expression_heads()[expression].convert("RGBA"))
    arr = np.asarray(head)
    rgb = arr[:, :, :3].astype(np.int16)
    # The expression-sheet heads include a blue collar.  It must not be pasted
    # into the body, otherwise it produces a bright horizontal band at the neck.
    blue = (rgb[:, :, 2] > 70) & (rgb[:, :, 2] > rgb[:, :, 0] * 1.2) & (arr[:, :, 3] > 100)
    rows = np.where(blue.sum(axis=1) > 5)[0]
    bottom = int(rows.min()) if len(rows) else head.height
    top = int(round(head.height * 0.20))
    patch = head.crop((0, top, head.width, bottom))

    scale = TARGET_FACE_WIDTH / max(1, patch.width)
    patch = patch.resize(
        (max(1, round(patch.width * scale)), max(1, round(patch.height * scale))),
        Image.Resampling.LANCZOS,
    )
    patch = clean_rgba(patch, minimum_island=30, reink=False)
    a = np.asarray(patch).copy()
    # Feather an ellipse inside the head instead of cutting a rectangle through
    # the neck.  The approved body head stays behind and supplies the cap,
    # hair and chin contour, so no body part is ever visibly joined.
    mask = Image.new("L", patch.size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((patch.width * 0.035, patch.height * 0.015,
                patch.width * 0.965, patch.height * 0.985), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(18)).resize(patch.size, Image.Resampling.LANCZOS)
    a[:, :, 3] = (a[:, :, 3].astype(np.float32) * (np.asarray(mask).astype(np.float32) / 255.0)).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


@lru_cache(maxsize=1)
def body_texture() -> Image.Image:
    body = _alpha_crop(pose_drawings()["3q"].convert("RGBA"))
    body = body.resize(
        (round(body.width * TEXTURE_HEIGHT / body.height), TEXTURE_HEIGHT),
        Image.Resampling.LANCZOS,
    )
    return clean_rgba(body, minimum_island=140)


@lru_cache(maxsize=None)
def _mouth_only(name: str) -> Image.Image:
    """Keep the drawn mouth, not the wide muzzle contour around it."""
    shape = mouth_shapes()[name].convert("RGBA")
    arr = np.asarray(shape)
    alpha = (arr[:, :, 3] > 8).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(alpha, connectivity=8)
    rgb = arr[:, :, :3].astype(np.int16)
    red = (rgb[:, :, 0] > 120) & ((rgb[:, :, 0] - rgb[:, :, 1]) > 45) & ((rgb[:, :, 0] - rgb[:, :, 2]) > 35)
    h, w = alpha.shape
    chosen: set[int] = set()
    if red.any():
        red_labels = {int(v) for v in np.unique(labels[red]) if v}
        chosen.update(red_labels)
    if red.any() and chosen:
        red_boxes = [tuple(int(v) for v in stats[r][:4]) for r in chosen]
        rx0 = min(b[0] for b in red_boxes)
        ry0 = min(b[1] for b in red_boxes)
        rx1 = max(b[0] + b[2] for b in red_boxes)
        ry1 = max(b[1] + b[3] for b in red_boxes)
        # Include dark ink that lies inside the mouth opening.  The wide muzzle
        # contour reaches outside this box and is deliberately discarded.
        for label in range(1, count):
            x, y, cw, ch, area = (int(v) for v in stats[label])
            inside = x >= rx0 - 10 and x + cw <= rx1 + 10 and y >= ry0 - 10 and y + ch <= ry1 + 10
            if label not in chosen and area >= 6 and inside:
                chosen.add(label)
    else:
        candidates = []
        for label in range(1, count):
            x, y, cw, ch, area = (int(v) for v in stats[label])
            if cw >= w * 0.85 or area < 12:
                continue
            candidates.append((area, label))
        if candidates:
            chosen.add(max(candidates)[1])
    if not chosen:
        chosen = {int(np.argmax(stats[:, cv2.CC_STAT_AREA]))}
    keep = np.isin(labels, list(chosen))
    out = arr.copy()
    out[:, :, 3] = np.where(keep, out[:, :, 3], 0)
    cut = Image.fromarray(out, "RGBA")
    bbox = cut.getbbox()
    return cut.crop(bbox) if bbox else cut


def _boxes_overlap(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax <= bx + bw + 8 and ax + aw + 8 >= bx and ay <= by + bh + 8 and ay + ah + 8 >= by


@lru_cache(maxsize=None)
def character_texture(expression: str = "neutral", mouth: str | None = None) -> Image.Image:
    """Composite one continuous body with one approved expression/viseme.

    The face patch is inserted *before* the mesh warp, so the mouth and eyes
    deform with the same weighted skin as the rest of the head.  No layer is
    animated separately and no joint is exposed.
    """
    if expression not in EXPRESSIONS:
        raise ValueError(f"unknown expression: {expression}")
    body = body_texture().copy()
    if expression != "neutral":
        # Inpaint the body's cheerful mouth before adding the expression.  The
        # patch is feathered, so any translucent rim must not reveal a ghost
        # smile underneath.
        arr = np.asarray(body).copy()
        mask = np.zeros(arr.shape[:2], np.uint8)
        cv2.ellipse(mask, (640, 372), (150, 70), 0, 0, 360, 255, -1)
        rgb = cv2.inpaint(arr[:, :, :3], mask, 7, cv2.INPAINT_TELEA)
        arr[:, :, :3] = rgb
        body = Image.fromarray(arr, "RGBA")
        patch = _face_patch(expression)
        x = (body.width - patch.width) // 2 + 18
        y = FACE_BOTTOM - patch.height
        body.alpha_composite(patch, (x, y))

    if mouth:
        shape = _mouth_only(mouth)
        scale = MOUTH_HEIGHT / max(1, shape.height)
        shape = shape.resize(
            (max(1, round(shape.width * scale)), MOUTH_HEIGHT),
            Image.Resampling.LANCZOS,
        )
        # A small counter-rotation follows the 3/4 muzzle angle.
        shape = shape.rotate(-7.0, resample=Image.Resampling.BICUBIC, expand=True)
        body.alpha_composite(shape, (MOUTH_CENTRE[0] - shape.width // 2,
                                     MOUTH_CENTRE[1] - shape.height // 2))
    return clean_rgba(body, minimum_island=140, reink=False)


def contact_sheet(path: Path) -> None:
    frames = [character_texture(e, m) for e, m in (
        ("neutral", None), ("neutral", "a"), ("sad", None),
        ("sad", "o"), ("angry", None), ("sad", "m"),
    )]
    pad = 18
    w = sum(f.width for f in frames) + pad * (len(frames) + 1)
    h = max(f.height for f in frames) + pad * 2
    sheet = Image.new("RGB", (w, h), (236, 226, 202))
    x = pad
    for f in frames:
        sheet.paste(f, (x, pad), f)
        x += f.width + pad
    sheet.save(path, quality=94)
