"""Ralle's TV-portal sequence, built only from approved raster artwork.

The realistic plate is used for the transition only; the cartoon world uses
the approved couch drawing and the approved pose/expression sheets. No
character is redrawn. Motion is produced with mesh warps, local displacement,
pose-to-pose sprites and a moving camera, not with still-image pans.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .config import ASSETS, FPS, ROOT
from .look import atmosphere
from .sheets import expression_heads, mouth_shapes, pose_drawings
from .warp import cover, mesh_warp

OUT_SIZE = (1080, 1920)
DURATION = 24.0
PROJECT = ROOT / "productions" / "ralle-tv-portal"
OUTPUT = ROOT / "output" / "wildwechsel-ralle-tv-portal-24s.mp4"
TIKTOK = ROOT / "output" / "wildwechsel-ralle-tv-portal-tiktok.mp4"
YOUTUBE = ROOT / "output" / "wildwechsel-ralle-tv-portal-youtube.mp4"
REAL = ASSETS / "realistic" / "07_Realistisch_Couch_Original.jpg"
CARTOON = ASSETS / "source" / "06_Cartoon_Couchszene.jpg"
VOICE_MODEL = ROOT / "models" / "voice.onnx"
FONT_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

LINES = [
    "Na super.",
    "Kaum sitzt man einmal in Ruhe auf der Couch, zieht einen der Fernseher durch die Mattscheibe.",
    "Und die Chips sind natürlich auch weg.",
    "Danke auch, Fernseher.",
]
VOICE_START = 10.4

# All visible times are in seconds. These are cut points, not image-pan cues.
CUT = {
    "real": (0.0, 3.6),
    "portal": (3.6, 4.2),
    "crash": (4.2, 5.3),
    "seated": (5.3, 6.25),
    "dazed": (6.25, 6.85),
    "seated2": (6.85, 7.8),
    "medium": (7.8, 10.4),
    "close1": (10.4, 13.8),
    "medium2": (13.8, 15.2),
    "close2": (15.2, 19.8),
    "medium3": (19.8, 21.8),
    "end": (21.8, 24.0),
}


def _smooth(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _ease_out(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 1.0 - (1.0 - value) ** 3


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT), size)


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg") or "/home/openhands/.local/bin/ffmpeg"
    if not Path(path).is_file():
        raise RuntimeError("ffmpeg is required; install a local build or add it to PATH")
    return path


@lru_cache(maxsize=1)
def _real_base() -> Image.Image:
    if not REAL.is_file():
        raise FileNotFoundError(f"realistic plate missing: {REAL}")
    return cover(Image.open(REAL).convert("RGB"), OUT_SIZE, (0.5, 0.5))


@lru_cache(maxsize=1)
def _cartoon_base() -> Image.Image:
    if not CARTOON.is_file():
        raise FileNotFoundError(f"approved couch drawing missing: {CARTOON}")
    return cover(Image.open(CARTOON).convert("RGB"), OUT_SIZE, (0.5, 0.5))


@lru_cache(maxsize=1)
def _room_right() -> Image.Image:
    """A second camera angle of the same room, without the seated figure.

    The right side of the approved couch drawing is empty. The crop starts
    beyond Ralle's sleeve, so the standing puppet is never composited over a
    second Ralle.
    """
    src = Image.open(CARTOON).convert("RGB")
    # Start beyond Ralle's sleeve; the right-hand room is empty.
    crop = src.crop((1200, 0, 1672, 941))
    base = cover(crop, OUT_SIZE, (0.5, 0.5))
    out = base.filter(ImageFilter.GaussianBlur(0.7))
    return ImageEnhance.Brightness(out).enhance(0.82)


@lru_cache(maxsize=1)
def _face_bg() -> Image.Image:
    room = cover(Image.open(CARTOON).convert("RGB"), OUT_SIZE, (0.5, 0.22))
    room = room.filter(ImageFilter.GaussianBlur(24))
    room = ImageEnhance.Brightness(room).enhance(0.38)
    room = ImageEnhance.Color(room).enhance(0.85)
    veil = Image.new("RGBA", OUT_SIZE, (23, 15, 26, 96))
    out = Image.alpha_composite(room.convert("RGBA"), veil)
    glow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    for cx, cy, r, col in ((150, 300, 180, (60, 150, 255, 20)),
                           (900, 260, 210, (255, 140, 60, 18)),
                           (560, 1450, 340, (120, 30, 20, 26))):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    return Image.alpha_composite(out, glow).convert("RGB")


@lru_cache(maxsize=1)
def _heads() -> dict[str, Image.Image]:
    prepared = {}
    for name, image in expression_heads().items():
        cut = image.convert("RGBA")
        cut = cut.crop(cut.getbbox() or (0, 0, 1, 1))
        # The scanned sheet leaves a pale fringe outside the ink. Erode the
        # matte by three pixels before scaling; the black contour survives.
        cut.putalpha(cut.getchannel("A").filter(ImageFilter.MinFilter(7)))
        cut = cut.resize((max(1, round(cut.width * 980 / cut.height)), 980), Image.Resampling.LANCZOS)
        prepared[name] = cut
    return prepared


@lru_cache(maxsize=1)
def _mouths() -> dict[str, Image.Image]:
    return {k: v.convert("RGBA") for k, v in mouth_shapes().items()}


@lru_cache(maxsize=1)
def _poses() -> dict[str, Image.Image]:
    poses = pose_drawings()
    result = {}
    for name in ("idle", "point", "wave", "run", "3q"):
        image = poses[name].convert("RGBA")
        bbox = image.getbbox()
        if bbox:
            image = image.crop(bbox)
        result[name] = image
    return result


def _fit_height(image: Image.Image, height: int) -> Image.Image:
    bbox = image.getbbox()
    if bbox:
        image = image.crop(bbox)
    scale = height / max(1, image.height)
    return image.resize((max(1, round(image.width * scale)), height), Image.Resampling.LANCZOS)


def _shadow(width: int, height: int = 120, alpha: int = 100) -> Image.Image:
    shadow = Image.new("RGBA", (width + 160, height + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(shadow)
    d.ellipse((25, 10, shadow.width - 25, height), fill=(0, 0, 0, alpha))
    return shadow.filter(ImageFilter.GaussianBlur(22))


def _paste_shaken(image: Image.Image, dx: float, dy: float) -> Image.Image:
    if abs(dx) < 0.2 and abs(dy) < 0.2:
        return image
    out = Image.new("RGB", image.size, (9, 7, 13))
    out.paste(image, (round(dx), round(dy)))
    return out


@lru_cache(maxsize=1)
def _fear_base() -> Image.Image:
    """Realistic fear insert from the approved 09 expression sheet.

    Only the head/neck is used; the different shirt is outside the crop. This
    is a short reaction cut, not a second character design.
    """
    src = Image.open(ASSETS / "realistic" / "09_Realistisch_Ansichten_Mimik.jpg").convert("RGB")
    crop = src.crop((1250, 700, 1536, 952))
    return cover(crop, OUT_SIZE, (0.5, 0.40))


def fear_frame(t: float) -> Image.Image:
    base = _fear_base()
    # keep the insert alive with a small handheld drift and a hard TV spill
    dx = 9 * math.sin(t * 31)
    dy = 6 * math.sin(t * 27 + 0.7)
    image = _paste_shaken(base, dx, dy)
    image = ImageEnhance.Brightness(image).enhance(0.58)
    image = ImageEnhance.Contrast(image).enhance(1.12)
    image = _tv_light(image, t)
    image = _speed_lines(image, t, 0.9)
    image = _particles(image, t, 0.7)
    # short white impact at the scare beat
    flash = _smooth((t - 2.28) / 0.06) * (1.0 - _smooth((t - 2.48) / 0.12))
    if flash > 0:
        image = Image.blend(image, Image.new("RGB", OUT_SIZE, (255, 245, 225)), flash * 0.55)
    return atmosphere(image, t, seed=round(t * 1000) + 111)


def _suction(image: Image.Image, t: float) -> Image.Image:
    """Pinch the realistic plate toward the off-screen TV on the left."""
    if t < 2.25:
        return image
    strength = _smooth((t - 2.25) / 1.25)
    if strength <= 0:
        return image
    arr = np.asarray(image)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = -0.08 * w, 0.38 * h
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy)
    falloff = np.exp(-r / (0.58 * w))
    scale = 1.0 + 1.08 * strength * falloff
    swirl = 0.16 * strength * falloff * np.sin(t * 12.0)
    cos_a, sin_a = np.cos(swirl), np.sin(swirl)
    src_x = cx + (dx * cos_a - dy * sin_a) * scale
    src_y = cy + (dx * sin_a + dy * cos_a) * scale
    src_y += 90.0 * strength * falloff
    src_x += 18.0 * strength * falloff * np.sin(src_y / 72.0 + t * 7.0)
    src_y += 12.0 * strength * falloff * np.cos(src_x / 96.0 - t * 5.0)
    map_x = src_x.astype(np.float32)
    map_y = src_y.astype(np.float32)
    out = cv2.remap(arr, map_x, map_y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return Image.fromarray(out)


def _tv_light(image: Image.Image, t: float) -> Image.Image:
    arr = np.asarray(image).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h
    flicker = 0.72 + 0.20 * math.sin(t * 13.0) + 0.08 * math.sin(t * 31.0 + 1.2)
    glow = np.exp(-(((nx + 0.06) / 0.42) ** 2 + ((ny - 0.42) / 0.60) ** 2))
    arr += glow[:, :, None] * np.array([42, 95, 145], dtype=np.float32) * flicker
    scan = (np.sin(yy * 1.35 + t * 22.0) > 0.72).astype(np.float32) * 0.04
    arr += scan[:, :, None] * np.array([50, 100, 150], dtype=np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _particles(image: Image.Image, t: float, amount: float = 1.0) -> Image.Image:
    if amount <= 0:
        return image
    out = image.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    rng = np.random.default_rng(20261206)
    n = int(52 * amount)
    for _ in range(n):
        phase = rng.random()
        speed = 0.35 + 1.1 * rng.random()
        p = (phase + t * speed) % 1.0
        x = (1.0 - p) * (OUT_SIZE[0] * 0.95) - 120
        y = rng.uniform(0.15, 0.95) * OUT_SIZE[1] + math.sin(t * 4 + phase * 9) * 22
        length = 8 + 55 * p
        alpha = int(30 + 120 * p)
        col = (220, 235, 255, alpha) if rng.random() > 0.25 else (255, 190, 105, alpha)
        d.line((x, y, x + length, y - 4), fill=col, width=1 + int(2 * rng.random()))
    return out.convert("RGB")


def _speed_lines(image: Image.Image, t: float, strength: float) -> Image.Image:
    if strength <= 0:
        return image
    out = image.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    cx, cy = 40, OUT_SIZE[1] * 0.38
    for i in range(22):
        ang = (i / 22) * math.tau + 0.2
        r0 = 300 + 80 * math.sin(i * 2.1 + t * 5)
        r1 = 1100 + 180 * math.sin(i * 1.3 + t * 4)
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        d.line((x0, y0, x1, y1), fill=(225, 240, 255, int(70 * strength)), width=2)
    return out.convert("RGB")


def _crt_bezel(image: Image.Image, strength: float) -> Image.Image:
    if strength <= 0:
        return image
    out = image.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    margin = int(18 + 18 * strength)
    d.rounded_rectangle((margin, margin, OUT_SIZE[0] - margin, OUT_SIZE[1] - margin),
                        radius=42, outline=(8, 8, 12, int(220 * strength)), width=margin)
    d.rounded_rectangle((margin + 5, margin + 5, OUT_SIZE[0] - margin - 5, OUT_SIZE[1] - margin - 5),
                        radius=38, outline=(120, 180, 230, int(55 * strength)), width=2)
    return out.convert("RGB")


def real_frame(t: float) -> Image.Image:
    if 2.28 <= t < 2.72:
        return fear_frame(t)
    phase = t * 2.1
    image = mesh_warp(_real_base(), cols=10, rows=14, amplitude=0.0018,
                      phase=phase, breath=0.55 * math.sin(phase * 1.15),
                      lean=0.0006 * math.sin(phase * 0.4))
    image = _suction(image, t)
    image = _tv_light(image, t)
    image = _speed_lines(image, t, _smooth((t - 2.2) / 1.2))
    image = _particles(image, t, _smooth((t - 2.0) / 1.0))
    shake = _smooth((t - 2.15) / 0.35) * (1.0 - 0.35 * _smooth((t - 3.2) / 0.4))
    dx = shake * 15 * math.sin(t * 47.0)
    dy = shake * 10 * math.sin(t * 39.0 + 1.1)
    image = _paste_shaken(image, dx, dy)
    image = _crt_bezel(image, _smooth((t - 3.15) / 0.45))
    return atmosphere(image, t, seed=round(t * 1000) + 101)


def portal_frame(t: float) -> Image.Image:
    p = _smooth((t - 3.6) / 0.6)
    base = real_frame(min(t, 3.58))
    arr = np.asarray(base).astype(np.float32)
    h, w = arr.shape[:2]
    shift = int(3 + 16 * p)
    arr[:, :, 0] = np.roll(arr[:, :, 0], shift, axis=1)
    arr[:, :, 2] = np.roll(arr[:, :, 2], -shift, axis=1)
    rng = np.random.default_rng(771 + round(t * 100))
    static = rng.normal(0, 22 + 55 * p, (h, w, 1)).astype(np.float32)
    arr = np.clip(arr + static, 0, 255)
    image = Image.fromarray(arr.astype(np.uint8))
    out = image.convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    cx, cy = 60, int(h * 0.38)
    radius = int(80 + 1400 * p)
    for i in range(5):
        rr = radius - i * 24
        if rr > 0:
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr),
                      outline=(235, 245, 255, int((80 - i * 12) * p)), width=5 + i * 2)
    flash = _smooth((p - 0.62) / 0.38)
    if flash > 0:
        d.rectangle((0, 0, w, h), fill=(255, 255, 255, int(220 * flash)))
    out = Image.alpha_composite(out, overlay).convert("RGB")
    return atmosphere(out, t, seed=round(t * 1000) + 202)


def crash_frame(t: float) -> Image.Image:
    p = _smooth((t - 4.2) / 1.0)
    bg = _room_right().copy()
    shake = 18 * (1.0 - p)
    bg = _paste_shaken(bg, shake * math.sin(t * 41), shake * math.sin(t * 33 + 0.4))
    sprite = _fit_height(_poses()["run"], 760)
    angle = -20 + 370 * p
    sprite = sprite.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    sprite = sprite.filter(ImageFilter.GaussianBlur(1.0 + 4.0 * (1.0 - p)))
    trail = sprite.copy()
    trail.putalpha(trail.getchannel("A").point(lambda v: int(v * 0.25)))
    x = -230 + 650 * p
    y = -130 + 980 * (p ** 1.6)
    frame = bg.convert("RGBA")
    frame.alpha_composite(trail, (round(x - 55), round(y + 20)))
    frame.alpha_composite(sprite, (round(x), round(y)))
    if p > 0.55:
        q = (p - 0.55) / 0.45
        d = ImageDraw.Draw(frame, "RGBA")
        rng = np.random.default_rng(440)
        for _ in range(46):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(20, 260) * q
            x0 = 520 + math.cos(ang) * dist
            y0 = 1260 + math.sin(ang) * dist * 0.55
            r = rng.uniform(6, 32) * q
            d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r),
                      fill=(245, 210, 155, int(80 * (1 - q * 0.7))))
    out = frame.convert("RGB")
    flash = _smooth((p - 0.82) / 0.18) * (1.0 - _smooth((t - 5.18) / 0.12))
    if flash > 0:
        out = Image.blend(out, Image.new("RGB", out.size, (255, 245, 220)), flash * 0.75)
    return atmosphere(out, t, seed=round(t * 1000) + 303)


def _dust_overlay(t: float) -> Image.Image:
    overlay = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    if t < 5.3 or t > 6.6:
        return overlay
    q = max(0.0, 1.0 - (t - 5.3) / 1.3)
    d = ImageDraw.Draw(overlay, "RGBA")
    rng = np.random.default_rng(981)
    for _ in range(40):
        x = rng.uniform(120, 960)
        y = rng.uniform(1050, 1800)
        r = rng.uniform(5, 28) * q
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 195, 145, int(70 * q)))
    return overlay.filter(ImageFilter.GaussianBlur(4))


def seated_frame(t: float, second: bool = False) -> Image.Image:
    base = _cartoon_base()
    phase = t * 1.8
    image = mesh_warp(base, cols=10, rows=14, amplitude=0.0025,
                      phase=phase, breath=0.45 * math.sin(phase),
                      lean=0.001 * math.sin(phase * 0.4))
    q = max(0.0, 1.0 - (t - 5.3) / 2.3)
    shake = 16 * q
    image = _paste_shaken(image, shake * math.sin(t * 37), shake * math.sin(t * 29 + 0.8))
    image = Image.alpha_composite(image.convert("RGBA"), _dust_overlay(t)).convert("RGB")
    return atmosphere(image, t, seed=round(t * 1000) + 404)


def _expression_at(t: float) -> str:
    cues = [
        (0.0, "smug"), (11.3, "smug"), (13.8, "angry"), (15.2, "sad"),
        (16.4, "smug"), (17.8, "angry"), (19.2, "smug"),
    ]
    name = cues[0][1]
    for when, value in cues:
        if t >= when:
            name = value
    return name


def _head_blend(name: str, t: float) -> Image.Image:
    heads = _heads()
    target = heads.get(name, heads["smug"])
    for cue, cue_name in ((11.3, "smug"), (13.8, "angry"), (15.2, "sad"),
                          (16.4, "smug"), (17.8, "angry"), (19.2, "smug")):
        if cue_name != name and 0 <= t - cue < 0.28:
            old = heads.get(_expression_at(cue - 0.001), heads["smug"])
            return Image.blend(old, target, _smooth((t - cue) / 0.28))
    return target


@lru_cache(maxsize=1)
def _viseme_timeline() -> tuple[tuple[float, float, str], ...]:
    path = PROJECT / "voice" / "lipsync.json"
    if not path.is_file():
        return ()
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple((float(seg["start"]), float(seg["end"]), str(seg["viseme"]).upper())
                 for seg in data.get("visemes", []))


def _viseme_at(t: float) -> str:
    for start, end, name in _viseme_timeline():
        if start <= t < end:
            return name
    return "REST"


def _mouth_overlay(head: Image.Image, t: float, head_name: str = "smug") -> Image.Image:
    """Draw a small inked mouth on the approved head.

    A blurred muzzle patch removes the closed mouth line without flattening
    the shading. The viseme is then drawn as a hand-inked shape, not a
    rectangular sprite, so it sits in the approved drawing.
    """
    if head_name not in {"smug", "surprised"}:
        return head
    name = _viseme_at(t)
    w, h = head.size
    cx, cy = round(w * 0.695), round(h * 0.695)
    prx, pry = round(w * 0.090), round(h * 0.047)
    box = (cx - prx, cy - pry, cx + prx, cy + pry)
    out = head.copy()
    patch = head.crop(box).filter(ImageFilter.GaussianBlur(5.0))
    mask = Image.new("L", (2 * prx, 2 * pry), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * prx - 1, 2 * pry - 1), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(3.0))
    out.paste(patch, (cx - prx, cy - pry), mask)

    d = ImageDraw.Draw(out, "RGBA")
    ink = (38, 22, 24, 255)
    dark = (48, 18, 24, 255)
    tongue = (188, 58, 66, 255)
    teeth = (246, 233, 201, 255)
    if name in {"M", "F", "L", "REST"}:
        d.arc((cx - round(w * 0.030), cy - round(h * 0.010),
               cx + round(w * 0.030), cy + round(h * 0.013)),
              start=12, end=168, fill=ink, width=max(3, round(w * 0.0038)))
        d.arc((cx - round(w * 0.032), cy + round(h * 0.005),
               cx + round(w * 0.032), cy + round(h * 0.020)),
              start=18, end=162, fill=(120, 74, 62, 150), width=2)
        return out

    specs = {
        "A": (0.058, 0.036),
        "E": (0.056, 0.030),
        "I": (0.050, 0.023),
        "O": (0.041, 0.038),
        "U": (0.035, 0.032),
    }
    rx = round(w * specs.get(name, (0.052, 0.030))[0])
    ry = round(h * specs.get(name, (0.052, 0.030))[1])
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=dark, outline=ink,
              width=max(3, round(w * 0.0038)))
    d.ellipse((cx - round(rx * 0.58), cy + round(ry * 0.02),
               cx + round(rx * 0.58), cy + round(ry * 0.88)), fill=tongue)
    if name in {"A", "E", "I"}:
        d.rectangle((cx - round(rx * 0.62), cy - round(ry * 0.58),
                     cx + round(rx * 0.62), cy - round(ry * 0.28)), fill=teeth)
    if name in {"O", "U"}:
        d.ellipse((cx - round(rx * 0.42), cy - round(ry * 0.48),
                   cx + round(rx * 0.42), cy + round(ry * 0.08)), fill=(30, 12, 18, 255))
    # A soft lower-lip shadow and two corner ticks keep the shape drawn.
    d.arc((cx - round(rx * 0.88), cy + round(ry * 0.05),
           cx + round(rx * 0.88), cy + round(ry * 1.22)),
          start=22, end=158, fill=(120, 74, 62, 190), width=2)
    for sx in (-1, 1):
        d.line((cx + sx * round(rx * 0.92), cy - round(ry * 0.22),
                cx + sx * round(rx * 1.06), cy - round(ry * 0.05)),
               fill=ink, width=2)
    return out


def closeup_frame(t: float, dazed: bool = False) -> Image.Image:
    name = "surprised" if dazed else _expression_at(t)
    head = _head_blend(name, t)
    if not dazed:
        head = _mouth_overlay(head, t, name)
    bob = 4.0 * math.sin(t * 2.7) + 2.0 * math.sin(t * 5.1)
    bg = _face_bg()
    out = bg.copy().convert("RGBA")
    x = (OUT_SIZE[0] - head.width) // 2
    y = 360 + round(bob)
    out.alpha_composite(head, (x, y))
    out = out.convert("RGB")
    out = _paste_shaken(out, 1.5 * math.sin(t * 0.9), 1.0 * math.sin(t * 0.7 + 0.4))
    return atmosphere(out, t, seed=round(t * 1000) + 505)


def _pose_at(t: float) -> tuple[str, float]:
    if 8.65 <= t < 9.35:
        return "wave", _smooth((t - 8.65) / 0.25)
    if 20.55 <= t < 21.25:
        return "wave", _smooth((t - 20.55) / 0.25)
    if 9.55 <= t < 10.2:
        return "idle", _smooth((t - 9.55) / 0.25)
    return "idle", 0.0


def medium_frame(t: float, end: bool = False) -> Image.Image:
    bg = _room_right().copy()
    bg = _paste_shaken(bg, 4.0 * math.sin(t * 0.42), 2.0 * math.sin(t * 0.31 + 0.6))
    pose_name, blend = _pose_at(t)
    pose = _fit_height(_poses()[pose_name], 1350)
    pose = mesh_warp(pose, cols=12, rows=16, amplitude=0.005,
                     phase=t * 2.0, breath=0.7 * math.sin(t * 2.1),
                     lean=0.002 * math.sin(t * 0.7))
    if 7.8 <= t < 8.25:
        rise = _ease_out((t - 7.8) / 0.45)
        pose = pose.resize((pose.width, max(1, round(pose.height * (0.84 + 0.16 * rise)))),
                           Image.Resampling.LANCZOS)
    if pose_name != "idle" and blend > 0:
        idle = _fit_height(_poses()["idle"], pose.height)
        idle = mesh_warp(idle, cols=12, rows=16, amplitude=0.005,
                         phase=t * 2.0, breath=0.7 * math.sin(t * 2.1),
                         lean=0.002 * math.sin(t * 0.7))
        w = max(pose.width, idle.width)
        a = Image.new("RGBA", (w, pose.height)); a.alpha_composite(idle, ((w - idle.width) // 2, 0))
        b = Image.new("RGBA", (w, pose.height)); b.alpha_composite(pose, ((w - pose.width) // 2, 0))
        pose = Image.blend(a, b, blend)
    frame = bg.convert("RGBA")
    shadow = _shadow(pose.width)
    frame.alpha_composite(shadow, ((OUT_SIZE[0] - shadow.width) // 2, 1745))
    frame.alpha_composite(pose, ((OUT_SIZE[0] - pose.width) // 2, 1840 - pose.height))
    out = frame.convert("RGB")
    return atmosphere(out, t, seed=round(t * 1000) + 606)


def end_frame(t: float) -> Image.Image:
    p = _smooth((t - 21.8) / 0.6)
    bg = _room_right().filter(ImageFilter.GaussianBlur(16))
    bg = ImageEnhance.Brightness(bg).enhance(0.28)
    out = bg.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    d.rectangle((0, 0, OUT_SIZE[0], OUT_SIZE[1]), fill=(7, 5, 12, 105))
    title = "WILDWECHSEL FM"
    sub = "FOLGE 01  ·  DURCH DIE MATTSCHEIBE"
    small = "RADIO FÜR DRAUSSEN"
    tf = _font(82, True); sf = _font(28, True); lf = _font(25)
    for text, font, y, col in ((title, tf, 720, (244, 236, 217)),
                               (sub, sf, 840, (242, 201, 76)),
                               (small, lf, 920, (205, 185, 160))):
        box = d.textbbox((0, 0), text, font=font)
        x = (OUT_SIZE[0] - (box[2] - box[0])) // 2
        d.text((x + 4, y + 5), text, font=font, fill=(0, 0, 0, int(160 * p)))
        d.text((x, y), text, font=font, fill=(*col, int(255 * p)))
    d.rectangle((0, 1700, OUT_SIZE[0], 1920), fill=(8, 6, 13, int(180 * p)))
    d.text((50, 1780), "WILDWECHSEL FM  ·  LOKAL PRODUZIERT", font=lf, fill=(220, 205, 180, int(210 * p)))
    return atmosphere(out.convert("RGB"), t, seed=round(t * 1000) + 707)


def frame_at(t: float) -> Image.Image:
    t = max(0.0, min(DURATION - 0.001, t))
    if t < CUT["real"][1]:
        return real_frame(t)
    if t < CUT["portal"][1]:
        return portal_frame(t)
    if t < CUT["crash"][1]:
        return crash_frame(t)
    if t < CUT["seated"][1]:
        return seated_frame(t)
    if t < CUT["dazed"][1]:
        return closeup_frame(t, dazed=True)
    if t < CUT["seated2"][1]:
        return seated_frame(t, second=True)
    if t < CUT["medium"][1]:
        return medium_frame(t)
    if t < CUT["close1"][1]:
        return closeup_frame(t)
    if t < CUT["medium2"][1]:
        return medium_frame(t)
    if t < CUT["close2"][1]:
        return closeup_frame(t)
    if t < CUT["medium3"][1]:
        return medium_frame(t, end=True)
    return end_frame(t)


# ---------------------------------------------------------------------------
# Audio: local Piper voice, procedural SFX and a small original synth bed.


def _wav_read(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate()
        channels = w.getnchannels()
        width = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        raise ValueError(f"expected 16-bit PCM: {path}")
    data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, rate


def _resample(data: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst:
        return data
    n = round(len(data) * dst / src)
    return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data).astype(np.float32)


def _write_wav(path: Path, data: np.ndarray, rate: int = 48000) -> None:
    data = np.clip(data, -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2 if data.ndim == 2 else 1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())


def _env(n: int, rate: int, start: float, attack: float, hold: float, release: float) -> np.ndarray:
    t = np.arange(n) / rate
    env = np.zeros(n, dtype=np.float32)
    a0 = start
    a1 = start + attack
    h1 = a1 + hold
    r1 = h1 + release
    env[(t >= a0) & (t < a1)] = (t[(t >= a0) & (t < a1)] - a0) / max(1e-4, attack)
    env[(t >= a1) & (t < h1)] = 1.0
    env[(t >= h1) & (t < r1)] = 1.0 - (t[(t >= h1) & (t < r1)] - h1) / max(1e-4, release)
    return env


def _synth_bed(rate: int, duration: float) -> np.ndarray:
    n = round(rate * duration)
    t = np.arange(n) / rate
    chords = [(110.0, 164.81, 220.0), (87.31, 130.81, 174.61),
              (130.81, 196.0, 261.63), (98.0, 146.83, 196.0)]
    out = np.zeros(n, dtype=np.float32)
    bar = duration / len(chords)
    for i, chord in enumerate(chords):
        start = i * bar
        local = np.clip((t - start) / bar, 0, 1)
        env = np.sin(np.pi * local) ** 0.7
        for f in chord:
            out += 0.012 * env * np.sin(2 * math.pi * f * t + 0.4 * i)
            out += 0.005 * env * np.sin(2 * math.pi * f * 2.01 * t)
    beat = (np.sin(2 * math.pi * 1.8 * t) > 0.97).astype(np.float32)
    out += 0.02 * beat * np.sin(2 * math.pi * 55 * t)
    return out.astype(np.float32)


def _sfx(rate: int, duration: float) -> np.ndarray:
    n = round(rate * duration)
    t = np.arange(n) / rate
    rng = np.random.default_rng(20261206)
    out = np.zeros(n, dtype=np.float32)
    out += 0.008 * np.sin(2 * math.pi * 60 * t) + 0.004 * np.sin(2 * math.pi * 120 * t)
    out += 0.004 * rng.normal(0, 1, n).astype(np.float32)
    env = _env(n, rate, 2.15, 0.15, 1.0, 0.45)
    noise = rng.normal(0, 1, n).astype(np.float32)
    noise = np.diff(noise, prepend=noise[0])
    out += 0.10 * env * noise
    env = _env(n, rate, 2.55, 0.35, 0.5, 0.5)
    out += 0.10 * env * np.sin(2 * math.pi * (70 + 130 * np.clip((t - 2.5) / 1.2, 0, 1)) * t)
    env = _env(n, rate, 3.55, 0.02, 0.25, 0.3)
    crackle = (rng.random(n) > 0.995).astype(np.float32) * rng.normal(0, 1, n).astype(np.float32)
    out += 0.16 * env * crackle
    env = _env(n, rate, 5.12, 0.005, 0.03, 0.55)
    out += 0.38 * env * np.sin(2 * math.pi * 52 * t) * np.exp(-np.maximum(0, t - 5.12) * 6)
    out += 0.20 * env * rng.normal(0, 1, n).astype(np.float32)
    env = _env(n, rate, 7.55, 0.04, 0.20, 0.35)
    out += 0.055 * env * np.sin(2 * math.pi * (180 + 50 * np.sin(2 * math.pi * 2.5 * t)) * t)
    env = _env(n, rate, 8.55, 0.03, 0.35, 0.25)
    out += 0.035 * env * np.diff(rng.normal(0, 1, n).astype(np.float32), prepend=0)
    env = _env(n, rate, 20.05, 0.005, 0.02, 0.20)
    out += 0.05 * env * np.sin(2 * math.pi * 740 * t)
    return out.astype(np.float32)


def _srt_time(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _write_captions(data: dict, path: Path) -> None:
    blocks = []
    for i, line in enumerate(data.get("lines", []), start=1):
        blocks.append(f"{i}\n{_srt_time(line['start'])} --> {_srt_time(line['end'])}\n{line['text']}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")


def build_voice(force: bool = False) -> dict:
    voice_dir = PROJECT / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    meta_path = voice_dir / "lipsync.json"
    raw = voice_dir / "voice.wav"
    if meta_path.is_file() and raw.is_file() and not force:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        _write_captions(data, voice_dir / "captions.srt")
        return data
    from tools.lipsync_de import build_timeline
    data = build_timeline(LINES, voice_dir, model=VOICE_MODEL, line_gap=0.22,
                          intro=VOICE_START, total=DURATION)
    _write_captions(data, voice_dir / "captions.srt")
    return data


def build_audio(force: bool = False) -> Path:
    mix_path = PROJECT / "mix.wav"
    if mix_path.is_file() and not force:
        return mix_path
    build_voice(force=force)
    voice_dir = PROJECT / "voice"
    raw = voice_dir / "voice.wav"
    fx = voice_dir / "voice-fx.wav"
    if force or not fx.is_file():
        af = (
            "highpass=f=72,lowpass=f=9000,"
            "equalizer=f=2450:t=q:w=1.5:g=1.1,"
            "acompressor=threshold=-21dB:ratio=4:attack=5:release=150,"
            "loudnorm=I=-16:TP=-1.5:LRA=8"
        )
        subprocess.run([_ffmpeg(), "-y", "-nostdin", "-i", str(raw), "-af", af,
                        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(fx)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rate = 48000
    n = round(DURATION * rate)
    voice, vrate = _wav_read(fx)
    voice = _resample(voice, vrate, rate)
    if len(voice) < n:
        voice = np.pad(voice, (0, n - len(voice)))
    voice = voice[:n]
    bed = _synth_bed(rate, DURATION)
    sfx = _sfx(rate, DURATION)
    t = np.arange(n) / rate
    speech = (t >= VOICE_START - 0.1) & (t <= 20.2)
    duck = np.ones(n, dtype=np.float32)
    duck[speech] = 0.45
    mix = voice * 0.95 + bed * duck + sfx
    left = mix + 0.10 * bed
    right = mix - 0.10 * bed
    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo *= min(1.0, 0.92 / peak)
    _write_wav(mix_path, stereo, rate)
    return mix_path


def render_video(force: bool = False, preview: bool = False, progress=None) -> Path:
    frames_dir = PROJECT / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    if progress:
        progress(0.02, "Tonspur und Stimme werden vorbereitet")
    build_audio(force=force)
    total = int(round(DURATION * FPS))
    if force or preview:
        for i in range(total):
            frame_at(i / FPS).save(frames_dir / f"frame_{i:05d}.png")
            if progress and i % 12 == 0:
                progress(0.05 + 0.88 * i / total, f"Frame {i + 1} von {total}")
    if preview:
        return frames_dir
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        _ffmpeg(), "-y", "-nostdin", "-framerate", str(FPS), "-i", str(frames_dir / "frame_%05d.png"),
        "-i", str(PROJECT / "mix.wav"), "-c:v", "libx264", "-preset", "medium",
        "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart",
        str(OUTPUT),
    ]
    if progress:
        progress(0.95, "MP4 wird encodiert")
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if progress:
        progress(1.0, "Fertig")
    return OUTPUT


def export_profiles(master: Path = OUTPUT, progress=None) -> tuple[Path, Path]:
    """Transcode the master for the two delivery targets.

    TikTok/Reels gets a 6 Mbit/s file; YouTube gets 12 Mbit/s. Both are
    1080x1920, 24 fps, H.264 High, AAC stereo and fast-start.
    """
    if not master.is_file():
        raise FileNotFoundError(master)
    jobs = (
        (TIKTOK, "6M", "8M", "12M", "128k"),
        (YOUTUBE, "12M", "16M", "24M", "192k"),
    )
    for i, (target, bitrate, maxrate, bufsize, audio) in enumerate(jobs):
        if progress:
            progress(0.05 + 0.45 * i, f"{target.name} wird encodiert")
        cmd = [
            _ffmpeg(), "-y", "-nostdin", "-i", str(master),
            "-c:v", "libx264", "-preset", "medium", "-b:v", bitrate,
            "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.2",
            "-c:a", "aac", "-b:a", audio, "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(target),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return TIKTOK, YOUTUBE


def make_contact_sheet() -> Path:
    times = [0.8, 2.8, 3.9, 4.7, 5.1, 5.8, 6.5, 8.4, 9.2, 11.4, 14.2, 16.2, 18.4, 20.8, 22.8]
    thumbs = []
    for t in times:
        im = frame_at(t).copy()
        im.thumbnail((300, 533), Image.Resampling.LANCZOS)
        thumbs.append((t, im))
    cols = 5
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * 310, rows * 570), (18, 14, 20))
    d = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(thumbs):
        x = (i % cols) * 310 + 5
        y = (i // cols) * 570 + 5
        sheet.paste(im, (x, y))
        d.text((x + 4, y + 540), f"{t:.1f}s", fill=(225, 215, 195))
    path = ROOT / "output" / "wildwechsel-ralle-tv-portal-contact.jpg"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=92)
    return path


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--contact", action="store_true")
    ap.add_argument("--profiles", action="store_true")
    args = ap.parse_args()
    if args.contact:
        print(make_contact_sheet())
    elif args.profiles:
        print(export_profiles())
    elif args.preview:
        print(render_video(force=True, preview=True))
    else:
        print(render_video(force=args.force))
