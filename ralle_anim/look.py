"""Atmospheric grade for the hand-drawn cartoon look.

The grade never draws a character. It only adds warm highlights, cool
shadows, a vignette, a soft light leak and deterministic film grain to an
already composited drawing.
"""
from __future__ import annotations

import numpy as np
from PIL import Image


def atmosphere(image: Image.Image, t: float, seed: int) -> Image.Image:
    arr = np.asarray(image.convert("RGB")).astype(np.float32)
    h, w = arr.shape[:2]
    arr = arr * np.array([1.035, 0.995, 0.945], dtype=np.float32)
    arr = np.clip(arr * 0.96 + 9.0, 0, 255)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2
    ny = (yy / h - 0.5) * 2
    vignette = np.clip(1.0 - 0.38 * (nx * nx + ny * ny) ** 0.72, 0.35, 1.0)
    arr *= vignette[:, :, None]
    leak = np.clip(1.0 - ((xx / w - 0.92) ** 2 + (yy / h - 0.05) ** 2) ** 0.5 / 0.65, 0, 1) ** 2
    arr += leak[:, :, None] * np.array([42, 17, 2], dtype=np.float32)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 5.2, (h, w, 1)).astype(np.float32)
    arr += grain
    arr[::3, :, :] *= 0.993
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
