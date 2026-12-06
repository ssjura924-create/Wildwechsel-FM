"""Organic raster deformation and 2D camera projection."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .errors import ProjectError


def _bicubic() -> int:
    return Image.Resampling.BICUBIC


def mesh_warp(image: Image.Image, cols: int = 10, rows: int = 14,
              amplitude: float = 0.012, phase: float = 0.0,
              breath: float = 0.0, lean: float = 0.0) -> Image.Image:
    """Deform a drawing with a small smooth mesh, not with vector shapes."""
    w, h = image.size
    if w < 8 or h < 8:
        return image.copy()
    xs = np.linspace(0, w, cols + 1)
    ys = np.linspace(0, h, rows + 1)
    src: list[list[tuple[float, float]]] = []
    for y in ys:
        row = []
        v = y / h
        for x in xs:
            u = x / w
            # Feet stay planted; the upper body sways and breathes.
            sway = amplitude * w * (v ** 1.55) * math.sin(phase + v * 1.7)
            chest = math.exp(-((v - 0.46) / 0.22) ** 2)
            head = math.exp(-((v - 0.10) / 0.12) ** 2)
            dx = sway + lean * w * (v ** 1.2)
            dy = -breath * h * 0.012 * chest + amplitude * h * 0.35 * head * math.sin(phase * 0.73 + 1.2)
            row.append((x + dx, y + dy))
        src.append(row)

    mesh: list[tuple[tuple[float, float, float, float], tuple[float, ...]]] = []
    for j in range(rows):
        for i in range(cols):
            p00, p10 = src[j][i], src[j][i + 1]
            p01, p11 = src[j + 1][i], src[j + 1][i + 1]
            box = (int(round(xs[i])), int(round(ys[j])), int(round(xs[i + 1])), int(round(ys[j + 1])))
            quad = (p00[0], p00[1], p01[0], p01[1], p11[0], p11[1], p10[0], p10[1])
            mesh.append((box, quad))
    return image.transform((w, h), Image.Transform.MESH, mesh, resample=_bicubic())


def _coefficients(dst: list[tuple[float, float]], src: list[tuple[float, float]]) -> tuple[float, ...]:
    matrix = []
    for (x, y), (u, v) in zip(dst, src):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    a = np.array(matrix, dtype=np.float64)
    # Solve A * coeff = source coordinates; PIL maps output pixels to input.
    rhs = np.array([c for pair in src for c in pair], dtype=np.float64)
    coeff = np.linalg.solve(a, rhs)
    return tuple(coeff)


def camera_transform(image: Image.Image, out_size: tuple[int, int], zoom: float,
                     center: tuple[float, float], angle: float = 0.0,
                     perspective: float = 0.0) -> Image.Image:
    """Project the world image with a virtual camera.

    zoom=1 shows the whole world. Larger values crop in. perspective bends the
    top and bottom of the source quad to suggest a low or high camera.
    """
    ww, wh = image.size
    ow, oh = out_size
    zoom = max(1.0, zoom)
    cw, ch = ww / zoom, wh / zoom
    cx, cy = center[0] * ww, center[1] * wh

    def rotate(x: float, y: float) -> tuple[float, float]:
        rad = math.radians(angle)
        dx, dy = x - cx, y - cy
        return cx + dx * math.cos(rad) - dy * math.sin(rad), cy + dx * math.sin(rad) + dy * math.cos(rad)

    half_w, half_h = cw / 2, ch / 2
    corners = [
        (cx - half_w, cy - half_h), (cx + half_w, cy - half_h),
        (cx + half_w, cy + half_h), (cx - half_w, cy + half_h),
    ]
    # Keystone: positive value makes the lower edge wider (low camera).
    p = max(-0.45, min(0.45, perspective))
    top_inset = p * half_w * 0.35
    bottom_inset = -p * half_w * 0.20
    corners[0] = (corners[0][0] + top_inset, corners[0][1])
    corners[1] = (corners[1][0] - top_inset, corners[1][1])
    corners[3] = (corners[3][0] + bottom_inset, corners[3][1])
    corners[2] = (corners[2][0] - bottom_inset, corners[2][1])
    corners = [rotate(x, y) for x, y in corners]
    dst = [(0.0, 0.0), (float(ow), 0.0), (float(ow), float(oh)), (0.0, float(oh))]
    coeff = _coefficients(dst, corners)
    return image.transform(out_size, Image.Transform.PERSPECTIVE, coeff, resample=_bicubic())


def cover(image: Image.Image, size: tuple[int, int], focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    """Scale and crop an imported image to fill size without distortion."""
    w, h = image.size
    tw, th = size
    scale = max(tw / w, th / h)
    resized = image.resize((max(1, round(w * scale)), max(1, round(h * scale))), _bicubic())
    rw, rh = resized.size
    x = round((rw - tw) * max(0.0, min(1.0, focus[0])))
    y = round((rh - th) * max(0.0, min(1.0, focus[1])))
    return resized.crop((x, y, x + tw, y + th))


def perspective_check() -> None:
    if not hasattr(Image.Transform, "PERSPECTIVE"):
        raise ProjectError("Pillow perspective transform unavailable.")
