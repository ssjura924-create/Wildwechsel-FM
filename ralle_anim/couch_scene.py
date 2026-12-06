"""A dialogue-free 15-second couch scene built from approved Ralle art.

The room and sitting Ralle come from the approved crayon-style couch drawing
``06_Cartoon_Couchszene.jpg``.  The face close-ups use the approved expression
heads from ``03``.  The remote, its click and the CRT insert are props; they do
not introduce a second character design.  All motion is interpolated with
smoothstep curves, small raster warps and a moving virtual camera.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import wave
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from .config import ASSETS, FPS, ROOT
from .look import atmosphere
from .sheets import expression_heads
from .warp import camera_transform, cover, mesh_warp

OUT_SIZE = (1080, 1920)
WORLD = (2160, 3840)
DURATION = 15.0
OUT_DIR = ROOT / "output"
PROJECT = ROOT / "productions" / "ralle-couch-episode-01"
SOURCE = ASSETS / "backgrounds" / "couch-scene.jpg"
CLICK_TIMES = (4.30, 11.48)
TV_ON = 4.48
STATIC_WINDOWS = ((10.92, 11.42), (11.88, 12.24))
TV_INSERT_WINDOWS = ((4.48, 5.72), (10.82, 11.82))


@dataclass(frozen=True)
class CouchShot:
    start: float
    end: float
    kind: str
    zoom_from: float = 1.0
    zoom_to: float = 1.04
    center: tuple[float, float] = (0.5, 0.5)
    angle: float = 0.0
    perspective: float = 0.0
    shake: float = 0.0


SHOTS = (
    CouchShot(0.0, 2.20, "world", 1.03, 1.075, (0.50, 0.50), 0.0, 0.0, 0.03),
    CouchShot(2.20, 3.38, "world", 1.12, 1.25, (0.58, 0.58), -0.5, 0.05, 0.04),
    CouchShot(3.38, 4.48, "remote", 1.02, 1.08, (0.50, 0.50), 0.0, 0.0, 0.04),
    CouchShot(4.48, 5.72, "tv", 1.04, 1.10, (0.50, 0.50), 0.0, 0.04, 0.06),
    CouchShot(5.72, 7.02, "world", 1.16, 1.28, (0.52, 0.46), 0.6, 0.05, 0.04),
    CouchShot(7.02, 9.02, "face", 1.00, 1.04, (0.50, 0.50), 0.0, 0.02, 0.03),
    CouchShot(9.02, 10.92, "face", 1.02, 1.11, (0.50, 0.50), -0.8, 0.04, 0.10),
    CouchShot(10.92, 11.82, "tv", 1.06, 1.18, (0.50, 0.50), 0.0, 0.04, 0.14),
    CouchShot(11.82, 13.38, "face", 1.02, 1.10, (0.50, 0.50), 0.8, 0.04, 0.08),
    CouchShot(13.38, 15.0, "world", 1.18, 1.00, (0.50, 0.47), -0.4, 0.0, 0.04),
)

EXPRESSION_CUES = (
    (0.0, "neutral", 0.0),
    (7.02, "neutral", 0.20),
    (7.62, "smug", 0.35),
    (9.02, "surprised", 0.22),
    (9.72, "laugh", 0.40),
    (10.92, "angry", 0.28),
    (11.82, "smug", 0.25),
    (12.48, "smug", 0.35),
    (13.38, "laugh", 0.30),
)


def _smooth(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _ease_out(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 1.0 - (1.0 - value) ** 3


def _ease_in_out(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 0.5 - 0.5 * math.cos(math.pi * value)


@lru_cache(maxsize=4)
def _source() -> Image.Image:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Approved couch reference missing: {SOURCE}")
    return Image.open(SOURCE).convert("RGB")


@lru_cache(maxsize=2)
def _base_world() -> Image.Image:
    frame = cover(_source(), WORLD, (0.5, 0.5))
    frame = ImageEnhance.Color(frame).enhance(0.96)
    frame = ImageEnhance.Brightness(frame).enhance(0.94)
    # A cool shadow on the right makes the later TV light read as a change.
    shadow = Image.new("RGBA", WORLD, (0, 0, 0, 0))
    d = ImageDraw.Draw(shadow)
    d.ellipse((-700, 200, 1900, 2400), fill=(0, 0, 0, 0))
    shadow = shadow.filter(ImageFilter.GaussianBlur(180))
    return Image.alpha_composite(frame.convert("RGBA"), shadow)


def _remove_paper(image: Image.Image) -> Image.Image:
    """Remove the connected paper-coloured background from an approved head.

    The expression sheet was scanned on cream paper.  A simple luminance key
    would eat the eye whites and shirt, so the paper is flood-filled from the
    border only and the enclosed drawing stays intact.
    """
    arr = np.asarray(image.convert("RGBA")).copy()
    rgb = arr[:, :, :3].astype(np.int16)
    h, w = rgb.shape[:2]
    corners = np.array([rgb[0, 0], rgb[0, w - 1], rgb[h - 1, 0], rgb[h - 1, w - 1]])
    paper = np.median(corners, axis=0)
    close = np.linalg.norm(rgb - paper[None, None, :], axis=2) < 118
    seen = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if close[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if close[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and close[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((nx, ny))
    arr[seen, 3] = 0
    return Image.fromarray(arr, "RGBA")


@lru_cache(maxsize=1)
def _head_layers() -> dict[str, Image.Image]:
    prepared: dict[str, Image.Image] = {}
    for name, image in expression_heads().items():
        cut = image.convert("RGBA")
        cut = cut.crop(cut.getbbox() or (0, 0, 1, 1))
        cut.putalpha(cut.getchannel("A").point(lambda v: 255 if v >= 128 else 0).filter(ImageFilter.MinFilter(5)))
        cut = cut.resize((max(1, round(cut.width * 1000 / cut.height)), 1000), Image.Resampling.LANCZOS)
        prepared[name] = cut
    width = max(im.width for im in prepared.values())
    result = {}
    for name, im in prepared.items():
        canvas = Image.new("RGBA", (width, 1000))
        canvas.alpha_composite(im, ((width - im.width) // 2, 0))
        result[name] = canvas
    return result


@lru_cache(maxsize=1)
def _pointer_hand() -> Image.Image:
    from .sheets import pose_drawings
    pose = pose_drawings()["point"].convert("RGBA")
    # The pointing pose contains the approved blue sleeve and open hand.
    hand = _remove_paper(pose.crop((190, 70, 322, 205)))
    return hand.crop(hand.getbbox() or (0, 0, 1, 1))


def _head_at(t: float) -> tuple[Image.Image, str]:
    heads = _head_layers()
    cues = EXPRESSION_CUES
    current = cues[0]
    previous = cues[0]
    for cue in cues:
        if cue[0] <= t:
            previous, current = current, cue
        else:
            break
    a = heads[current[1]]
    p = 1.0
    if previous is not current and current[2] > 0:
        p = min(1.0, max(0.0, (t - current[0]) / current[2]))
    if previous is not current and p < 1.0:
        b = heads[previous[1]]
        a = Image.blend(a, b, _smooth(1.0 - p))
    return a, current[1]


@lru_cache(maxsize=1)
def _face_background() -> Image.Image:
    """A soft room bokeh without a second Ralle; nothing is redrawn."""
    yy, xx = np.mgrid[0:OUT_SIZE[1], 0:OUT_SIZE[0]].astype(np.float32)
    p = yy / (OUT_SIZE[1] - 1)
    top = np.array([129, 83, 61], dtype=np.float32)
    bottom = np.array([35, 24, 30], dtype=np.float32)
    arr = top[None, None, :] * (1 - p[:, :, None]) + bottom[None, None, :] * p[:, :, None]
    arr += np.random.default_rng(8).normal(0, 2.0, (OUT_SIZE[1], OUT_SIZE[0], 1))
    bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    room = cover(_source(), OUT_SIZE, (0.5, 0.25))
    room = room.filter(ImageFilter.GaussianBlur(28))
    room = ImageEnhance.Brightness(room).enhance(0.42).convert("RGBA")
    bg = Image.blend(bg, room, 0.48)
    body = cover(_source().crop((160, 430, 1120, 850)), (1180, 760), (0.45, 0.4))
    body = body.filter(ImageFilter.GaussianBlur(13))
    body = ImageEnhance.Brightness(body).enhance(0.58).convert("RGBA")
    body_mask = Image.new("L", body.size, 0)
    bd = ImageDraw.Draw(body_mask)
    for yy in range(body.height):
        bd.line((0, yy, body.width, yy), fill=int(210 * max(0.0, (yy - 40) / 340)))
    body_mask = body_mask.filter(ImageFilter.GaussianBlur(55))
    body.putalpha(body_mask)
    bg.alpha_composite(body, (-40, 1120))
    # Warm lamp bokeh and a cool television glow.
    bokeh = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(bokeh)
    for cx, cy, r, col in ((160, 250, 130, (255, 150, 55, 28)), (210, 360, 70, (255, 190, 90, 22)),
                           (930, 250, 160, (75, 160, 230, 18)), (850, 430, 90, (100, 190, 255, 14))):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    bg = Image.alpha_composite(bg, bokeh.filter(ImageFilter.GaussianBlur(70)))
    return bg


def _expression_plate(t: float) -> Image.Image:
    """Close-up using an approved expression head over an atmospheric plate."""
    bg = _face_background()
    head, name = _head_at(t)
    target_h = 1180
    target_w = round(head.width * target_h / max(1, head.height))
    head = head.resize((target_w, target_h), Image.Resampling.LANCZOS)
    # Feather the clean silhouette and dissolve its outer edge into the room.
    ha = np.asarray(head).copy()
    ah, aw = ha.shape[:2]
    yy, xx = np.mgrid[0:ah, 0:aw].astype(np.float32)
    dist = np.sqrt(((xx / aw - 0.5) / 0.58) ** 2 + ((yy / ah - 0.47) / 0.58) ** 2)
    radial = np.clip(1.0 - (dist - 0.64) / 0.30, 0.0, 1.0)
    ha[:, :, 3] = (ha[:, :, 3].astype(np.float32) * radial).astype(np.uint8)
    head = Image.fromarray(ha, "RGBA")
    head.putalpha(head.getchannel("A").filter(ImageFilter.GaussianBlur(1.0)))
    phase = t * 1.8
    bob = 8.0 * math.sin(phase * 1.2)
    tilt = 1.0 * math.sin(phase * 0.73)
    head = mesh_warp(head, cols=10, rows=12, amplitude=0.0045, phase=phase, breath=0.18)
    head = head.rotate(tilt, resample=Image.Resampling.BICUBIC, center=(head.width / 2, head.height * 0.52))
    x = (OUT_SIZE[0] - head.width) // 2 + int(8 * math.sin(phase * 0.41))
    y = 180 + int(bob)
    # Soft contact shadow behind the head keeps the cutout from floating.
    shadow = Image.new("RGBA", head.size, (0, 0, 0, 0))
    shadow.putalpha(head.getchannel("A").point(lambda v: int(v * 0.28)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    bg.alpha_composite(shadow, (x + 18, y + 26))
    bg.alpha_composite(head, (x, y))
    # TV-side light: cool rim, warm centre.
    light = _screen_light(t, OUT_SIZE, (0.84, 0.38), 0.55)
    bg = Image.alpha_composite(bg, light)
    # Soft bottom falloff hides the cut at the chest and keeps the portrait
    # cinematic rather than sticker-like.
    fade = Image.new("L", OUT_SIZE, 0)
    fd = ImageDraw.Draw(fade)
    for yy in range(1120, 1600):
        fd.line((0, yy, OUT_SIZE[0], yy), fill=int((yy - 1120) / 480 * 190))
    fade = fade.filter(ImageFilter.GaussianBlur(45))
    dark = Image.new("RGBA", OUT_SIZE, (10, 7, 10, 0))
    dark.putalpha(fade)
    bg = Image.alpha_composite(bg, dark)
    out = atmosphere(bg.convert("RGB"), t, seed=round(t * 1000) + 47)
    # A gentle vignette and a soft focus edge simulate a longer lens.
    arr = np.asarray(out).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    vig = np.clip(1.0 - 0.32 * (nx * nx + ny * ny), 0.48, 1.0)
    arr *= vig[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _screen_light(t: float, size: tuple[int, int], focus: tuple[float, float],
                  strength: float) -> Image.Image:
    w, h = size
    screen_on = t >= TV_ON and not _is_static(t)
    if not screen_on:
        return Image.new("RGBA", size, (0, 0, 0, 0))
    flicker = 0.82 + 0.10 * math.sin(t * 17.0) + 0.08 * math.sin(t * 31.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    radius = np.sqrt(((xx / w - focus[0]) / 0.58) ** 2 + ((yy / h - focus[1]) / 0.58) ** 2)
    glow = np.clip(1.0 - radius, 0, 1) ** 1.7
    rgba = np.zeros((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = 92.0
    rgba[:, :, 1] = 178.0
    rgba[:, :, 2] = 240.0
    rgba[:, :, 3] = glow * 62.0 * strength * flicker
    return Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")


def _is_static(t: float) -> bool:
    return any(a <= t < b for a, b in STATIC_WINDOWS)


def _tv_insert(t: float) -> Image.Image:
    """A full-frame CRT insert; the screen shows approved background art."""
    bg = cover(_source(), OUT_SIZE, (0.5, 0.42)).filter(ImageFilter.GaussianBlur(20))
    bg = ImageEnhance.Brightness(bg).enhance(0.30).convert("RGBA")
    bg = Image.alpha_composite(bg, Image.new("RGBA", OUT_SIZE, (9, 8, 12, 120)))
    # Bezel geometry.
    canvas = bg
    d = ImageDraw.Draw(canvas)
    outer = (92, 300, 988, 1340)
    screen = (150, 356, 930, 1218)
    d.rounded_rectangle(outer, radius=52, fill=(44, 25, 19, 255), outline=(12, 7, 7, 255), width=9)
    d.rounded_rectangle((outer[0] + 18, outer[1] + 16, outer[2] - 18, outer[3] - 18), radius=38,
                        fill=(20, 19, 22, 255), outline=(6, 6, 8, 255), width=5)
    d.rounded_rectangle(screen, radius=38, fill=(15, 28, 28, 255), outline=(5, 7, 8, 255), width=5)
    if t >= TV_ON:
        if _is_static(t):
            rng = np.random.default_rng(int(t * 1000) + 13)
            noise = rng.integers(30, 215, (screen[3] - screen[1], screen[2] - screen[0], 3), dtype=np.uint8)
            program = Image.fromarray(noise).convert("RGBA")
        else:
            program = cover(_source().crop((258, 0, 548, 238)), (screen[2] - screen[0], screen[3] - screen[1]), (0.5, 0.5))
            program = ImageEnhance.Color(program).enhance(1.14)
            program = ImageEnhance.Brightness(program).enhance(0.98)
            # Scanlines and a slow rolling band; no station logo or text.
            px = program.load()
            for y in range(program.height):
                factor = 0.82 if y % 4 < 2 else 1.0
                for x in range(program.width):
                    r, g, b = px[x, y][:3]
                    px[x, y] = (int(r * factor), int(g * factor), int(b * factor))
            band = Image.new("RGBA", program.size, (0, 0, 0, 0))
            bd = ImageDraw.Draw(band)
            by = int((t * 95) % (program.height + 160)) - 80
            bd.rectangle((0, by, program.width, by + 34), fill=(230, 245, 255, 16))
            program = Image.alpha_composite(program.convert("RGBA"), band)
        canvas.alpha_composite(program, (screen[0] + 5, screen[1] + 5))
        # Glass reflection and CRT glow.
        glass = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glass)
        gd.polygon([(screen[0] + 35, screen[1] + 25), (screen[0] + 420, screen[1] + 25),
                    (screen[0] + 280, screen[3] - 25), (screen[0] + 35, screen[3] - 25)],
                   fill=(220, 240, 255, 18))
        canvas = Image.alpha_composite(canvas, glass)
        glow = _screen_light(t, OUT_SIZE, (0.5, 0.45), 0.9)
        canvas = Image.alpha_composite(canvas, glow)
    else:
        # A faint reflection in the dark glass.
        refl = cover(_source(), (screen[2] - screen[0], screen[3] - screen[1]), (0.5, 0.2)).filter(ImageFilter.GaussianBlur(18))
        refl = ImageEnhance.Brightness(refl).enhance(0.22).convert("RGBA")
        canvas.alpha_composite(refl, (screen[0] + 5, screen[1] + 5))
    # Speaker grill and knobs.
    d = ImageDraw.Draw(canvas)
    for y in range(690, 1130, 18):
        d.line((938, y, 972, y), fill=(6, 5, 7, 210), width=5)
    for ky, r in ((470, 16), (530, 13)):
        d.ellipse((946 - r, ky - r, 946 + r, ky + r), fill=(194, 141, 52, 255), outline=(10, 7, 6, 255), width=4)
    # Stand and contact shadow.
    d.rounded_rectangle((180, 1330, 900, 1384), radius=12, fill=(54, 30, 20, 255), outline=(12, 7, 5, 255), width=5)
    d.rounded_rectangle((254, 1380, 302, 1580), radius=10, fill=(35, 20, 14, 255), outline=(10, 6, 5, 255), width=4)
    d.rounded_rectangle((778, 1380, 826, 1580), radius=10, fill=(35, 20, 14, 255), outline=(10, 6, 5, 255), width=4)
    d.ellipse((150, 1550, 930, 1620), fill=(0, 0, 0, 90))
    out = atmosphere(canvas.convert("RGB"), t, seed=round(t * 1000) + 91)
    return out


def _remote() -> Image.Image:
    im = Image.new("RGBA", (150, 300))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 8, 140, 290), radius=30, fill=(38, 35, 38, 255), outline=(8, 7, 9, 255), width=6)
    d.rounded_rectangle((34, 30, 116, 78), radius=11, fill=(19, 18, 22, 255), outline=(218, 65, 46, 255), width=5)
    for row in range(4):
        for col in range(3):
            x = 38 + col * 27
            y = 105 + row * 34
            d.ellipse((x, y, x + 16, y + 16), fill=(168, 147, 117, 255), outline=(8, 7, 8, 255), width=2)
    d.line((48, 260, 102, 260), fill=(125, 112, 100, 255), width=4)
    return im


def _hand_pose(t: float) -> tuple[Image.Image, tuple[int, int]] | None:
    if not (3.10 <= t < 4.52):
        return None
    hand = _pointer_hand().resize((360, 368), Image.Resampling.LANCZOS)
    # An eased reach from off-frame right to the remote; no linear robot motion.
    reach = _ease_in_out((t - 3.10) / 0.90)
    lift = _ease_out((t - 4.02) / 0.45) if t > 4.02 else 0.0
    x = int(_lerp(2300, 1740, reach))
    y = int(_lerp(3330, 3000, reach) - 86 * lift)
    angle = -20.0 * (1.0 - reach) + 3.0 * math.sin(t * 3.0)
    hand = hand.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    return hand, (x, y)


def _world_plate(t: float) -> Image.Image:
    base = _base_world().copy()
    phase = t * 1.75
    breath = math.sin(phase * 1.1)
    # Very small global warp; preserves the artist's linework while the couch
    # and Ralle settle. The face does the expressive work.
    base = mesh_warp(base, cols=12, rows=20, amplitude=0.0024,
                     phase=phase, breath=breath, lean=0.0025 * math.sin(phase * 0.47))
    # Remote on the coffee table.
    rem = _remote()
    rx, ry = 1728, 3040
    if 4.30 <= t < 4.58:
        flash = Image.new("RGBA", rem.size, (0, 0, 0, 0))
        ImageDraw.Draw(flash).rounded_rectangle((30, 26, 120, 82), radius=12,
                                                fill=(255, 110, 70, 120))
        rem = Image.alpha_composite(rem, flash)
    if t < 4.46 or t >= 12.0:
        # At the end the remote rests on the armrest again; before the reach it
        # waits on the table.
        if t >= 12.0:
            base.alpha_composite(rem, (1840, 2840))
        else:
            base.alpha_composite(rem, (rx, ry))
    if 3.10 <= t < 4.46:
        hand_data = _hand_pose(t)
        if hand_data:
            hand, (hx, hy) = hand_data
            shadow = Image.new("RGBA", hand.size, (0, 0, 0, 0))
            shadow.putalpha(hand.getchannel("A").point(lambda v: int(v * 0.26)))
            shadow = shadow.filter(ImageFilter.GaussianBlur(10))
            base.alpha_composite(shadow, (hx + 10, hy + 16))
            base.alpha_composite(hand, (hx, hy))
    if t >= TV_ON:
        base = Image.alpha_composite(base, _screen_light(t, WORLD, (0.82, 0.32), 0.65))
    return base


def _remote_plate(t: float) -> Image.Image:
    """Close-up on the remote and the reaching hand, cut from approved art."""
    bg = cover(_source().crop((760, 560, 1672, 941)), OUT_SIZE, (0.5, 0.55))
    bg = bg.filter(ImageFilter.GaussianBlur(7))
    bg = ImageEnhance.Brightness(bg).enhance(0.62)
    bg = ImageEnhance.Color(bg).enhance(1.08).convert("RGBA")
    # Warm key light from the room.
    warm = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(warm).ellipse((-260, -120, 1320, 1500), fill=(255, 154, 64, 18))
    bg = Image.alpha_composite(bg, warm.filter(ImageFilter.GaussianBlur(100)))
    rem = _remote().resize((240, 480), Image.Resampling.LANCZOS)
    rx, ry = 690, 780
    shadow = Image.new("RGBA", rem.size, (0, 0, 0, 0))
    shadow.putalpha(rem.getchannel("A").point(lambda v: int(v * 0.34)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    bg.alpha_composite(shadow, (rx + 18, ry + 24))
    bg.alpha_composite(rem, (rx, ry))
    if 3.48 <= t < 4.52:
        hand = ImageOps.mirror(_pointer_hand().resize((500, 512), Image.Resampling.LANCZOS))
        p = _ease_in_out((t - 3.44) / 0.62)
        lift = _ease_out((t - 4.08) / 0.36) if t > 4.08 else 0.0
        x = int(_lerp(1000, 500, p))
        y = int(_lerp(1450, 860, p) - 44 * lift)
        hand = hand.rotate(22 * (1.0 - p) - 2.0 * math.sin(t * 3.0),
                           resample=Image.Resampling.BICUBIC, expand=True)
        hs = Image.new("RGBA", hand.size, (0, 0, 0, 0))
        hs.putalpha(hand.getchannel("A").point(lambda v: int(v * 0.26)))
        hs = hs.filter(ImageFilter.GaussianBlur(12))
        bg.alpha_composite(hs, (x + 10, y + 16))
        bg.alpha_composite(hand, (x, y))
    if 4.24 <= t < 4.48:
        flash = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(flash).ellipse((735, 826, 875, 900), fill=(255, 95, 65, 105))
        bg = Image.alpha_composite(bg, flash.filter(ImageFilter.GaussianBlur(24)))
    return atmosphere(bg.convert("RGB"), t, seed=round(t * 1000) + 53)


def _shot_at(t: float) -> CouchShot:
    for shot in SHOTS:
        if shot.start <= t < shot.end:
            return shot
    return SHOTS[-1]


def _world_shot(shot: CouchShot, t: float) -> Image.Image:
    span = max(0.001, shot.end - shot.start)
    p = max(0.0, min(1.0, (t - shot.start) / span))
    zoom = _lerp(shot.zoom_from, shot.zoom_to, p)
    center = shot.center
    plate = _world_plate(t)
    if shot.shake:
        dx = shot.shake * 0.0018 * math.sin(t * 7.2 + 0.4)
        dy = shot.shake * 0.0012 * math.sin(t * 5.1 + 2.0)
        center = (center[0] + dx, center[1] + dy)
    out = camera_transform(plate, OUT_SIZE, zoom, center, shot.angle, shot.perspective)
    return atmosphere(out, t, seed=round(t * 1000) + 23)


def _face_shot(shot: CouchShot, t: float) -> Image.Image:
    # The separate face plate is intentionally a cut, like a 2D animation.
    return _expression_plate(t)


def _tv_shot(shot: CouchShot, t: float) -> Image.Image:
    img = _tv_insert(t)
    # Slow optical push keeps the insert from feeling like a static slide.
    span = max(0.001, shot.end - shot.start)
    p = max(0.0, min(1.0, (t - shot.start) / span))
    zoom = _lerp(shot.zoom_from, shot.zoom_to, p)
    w, h = img.size
    cw, ch = int(w / zoom), int(h / zoom)
    x = int((w - cw) * shot.center[0])
    y = int((h - ch) * shot.center[1])
    img = img.crop((x, y, x + cw, y + ch)).resize(OUT_SIZE, Image.Resampling.LANCZOS)
    if shot.shake:
        img = img.rotate(shot.shake * 0.5 * math.sin(t * 9.0), resample=Image.Resampling.BICUBIC)
    return img


def render_frame(t: float) -> Image.Image:
    shot = _shot_at(t)
    if shot.kind == "face":
        return _face_shot(shot, t)
    if shot.kind == "tv":
        return _tv_shot(shot, t)
    if shot.kind == "remote":
        return _remote_plate(t)
    return _world_shot(shot, t)


def _wav_write(path: Path, data: np.ndarray, rate: int = 48000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.clip(data, -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())


def build_audio(path: Path | None = None, duration: float = DURATION) -> Path:
    """Wordless room tone, couch creaks, remote clicks, TV hum/static, soft pad."""
    path = path or PROJECT / "audio" / "scene.wav"
    rate = 48000
    n = int(round(duration * rate))
    t = np.arange(n, dtype=np.float64) / rate
    rng = np.random.default_rng(20261205)
    # Warm room tone and a very quiet low synth pad; no voice, no dialogue.
    room = rng.normal(0, 0.007, n)
    room = np.convolve(room, np.array([0.22, 0.56, 0.22]), mode="same")
    pad = np.zeros(n, dtype=np.float64)
    for freq, amp in ((130.81, 0.004), (164.81, 0.003), (196.00, 0.003), (261.63, 0.002)):
        pad += amp * np.sin(2 * np.pi * freq * t + 0.7 * np.sin(2 * np.pi * 0.08 * t))
    envelope = 0.55 + 0.45 * np.sin(2 * np.pi * 0.07 * t) ** 2
    pad *= envelope
    left = room + pad
    right = room * 0.96 + np.roll(pad, 240)
    # Couch creaks.
    for start, length, freq in ((2.55, 0.34, 92.0), (7.20, 0.28, 78.0), (13.30, 0.24, 105.0)):
        a, b = int(start * rate), int((start + length) * rate)
        tt = np.arange(b - a) / rate
        env = np.exp(-tt * 7.0) * (1.0 - np.exp(-tt * 80.0))
        creak = np.sin(2 * np.pi * (freq + 22 * tt) * tt) * env * 0.018
        left[a:b] += creak
        right[a:b] += creak * 0.8
    # Remote click: a short noisy transient followed by a tiny plastic body.
    for click in CLICK_TIMES:
        a = int(click * rate)
        length = int(0.12 * rate)
        tt = np.arange(length) / rate
        env = np.exp(-tt * 55.0)
        noise = rng.normal(0, 0.16, length) * env
        beep = 0.16 * np.sin(2 * np.pi * 1350 * tt) * env
        left[a:a + length] += noise + beep
        right[a:a + length] += noise * 0.9 + beep
    # TV switch-on and hum; wordless static only.
    a = int(TV_ON * rate)
    tt = np.arange(int(1.4 * rate)) / rate
    static = rng.normal(0, 0.035, len(tt)) * (np.exp(-tt * 3.0) + 0.16)
    left[a:a + len(tt)] += static
    right[a:a + len(tt)] += np.roll(static, 70)
    hum = 0.009 * np.sin(2 * np.pi * 60 * t) + 0.006 * np.sin(2 * np.pi * 120 * t)
    hum_env = np.clip((t - TV_ON) / 0.35, 0, 1) * np.clip((15.0 - t) / 0.5, 0, 1)
    left += hum * hum_env
    right += hum * hum_env * 0.9
    for start, end in STATIC_WINDOWS:
        a, b = int(start * rate), int(end * rate)
        static = rng.normal(0, 0.055, b - a)
        fade = np.minimum(np.arange(b - a) / (0.05 * rate), 1.0)
        left[a:b] += static * fade
        right[a:b] += np.roll(static, 120) * fade
    # Gentle bus compression and a soft top/bottom fade.
    mix = np.stack([left, right], axis=1)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix *= min(1.0, 0.82 / peak)
    fade_in = int(0.15 * rate)
    fade_out = int(0.45 * rate)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    _wav_write(path, mix)
    return path


def render_video(output: Path | None = None,
                 progress: Callable[[float, str], None] | None = None,
                 workers: int = 4) -> Path:
    import concurrent.futures
    import multiprocessing

    output = output or OUT_DIR / "wildwechsel-ralle-couch-episode-01-15s.mp4"
    frames = PROJECT / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    total = int(round(DURATION * FPS))
    jobs = [(i, i / FPS, str(frames / f"frame_{i:05d}.png")) for i in range(total)]
    started = 0
    if workers > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers,
                                                    mp_context=multiprocessing.get_context("fork")) as pool:
            futures = [pool.submit(_render_job, job) for job in jobs]
            for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
                future.result()
                started = done
                if progress:
                    progress(done / total, f"Frame {done}/{total}")
    else:
        for done, job in enumerate(jobs, 1):
            _render_job(job)
            started = done
            if progress:
                progress(done / total, f"Frame {done}/{total}")
    audio = build_audio()
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(frames / "frame_%05d.png"),
        "-i", str(audio), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
        "-crf", "20", "-maxrate", "16M", "-bufsize", "28M", "-c:a", "aac",
        "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{DURATION:.3f}",
        "-movflags", "+faststart", str(output),
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    info = {
        "id": "ralle-couch-episode-01",
        "title": "Ralle – Couch, Fernbedienung, Fernsehreaktion (ohne Dialog)",
        "duration": DURATION,
        "fps": FPS,
        "size": list(OUT_SIZE),
        "audio": "local wordless sound design",
        "video": str(output.relative_to(ROOT)) if output.is_relative_to(ROOT) else str(output),
        "approved_source": str(SOURCE.relative_to(ROOT)),
        "notes": "Kein Dialog, keine Untertitel, keine neuen Charakterdesigns.",
    }
    PROJECT.mkdir(parents=True, exist_ok=True)
    (PROJECT / "production.json").write_text(json.dumps(info, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    return output


def _render_job(job: tuple[int, float, str]) -> int:
    index, t, filename = job
    render_frame(t).save(filename)
    return index


def contact_sheet(path: Path | None = None) -> Path:
    times = (0.7, 2.5, 3.9, 5.2, 6.4, 8.0, 9.6, 11.2, 12.9, 14.4)
    thumbs = []
    for t in times:
        im = render_frame(t).copy()
        im.thumbnail((360, 640), Image.Resampling.LANCZOS)
        thumbs.append(im.convert("RGB"))
    cols = 5
    rows = 2
    out = Image.new("RGB", (cols * 360, rows * 640), (22, 17, 15))
    for i, im in enumerate(thumbs):
        x = (i % cols) * 360 + (360 - im.width) // 2
        y = (i // cols) * 640 + (640 - im.height) // 2
        out.paste(im, (x, y))
    path = path or OUT_DIR / "ralle-couch-episode-01-contact.jpg"
    out.save(path, quality=92)
    return path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--contact", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    if args.still is not None:
        path = OUT_DIR / f"couch-preview-{args.still:05.2f}.jpg"
        render_frame(args.still).save(path, quality=94)
        print(path)
    elif args.contact:
        print(contact_sheet())
    elif args.render:
        print(render_video(workers=args.workers))
