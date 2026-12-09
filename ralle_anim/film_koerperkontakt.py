"""Ralle - "Körperkontakt" (new 22 s short, 16:9).

The realistic half uses only the restored original living-room clip.  The
cartoon half uses only the approved raster drawings.  The two halves are
connected by a continuous image warp and a mesh-deformed cartoon character;
there is no replacement character, no generated video and no paid service.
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

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .config import ASSETS, FPS, ROOT
from .look import atmosphere
from .mesh_character import character_texture
from .mesh_rig import GlassPose, REST, build_mesh, deform, interpolate_keys, warp
from .warp import cover

OUT_SIZE = (1080, 1920)
DURATION = 22.0
PROJECT = ROOT / "productions" / "ralle-koerperkontakt"
OUTPUT = ROOT / "output" / "wildwechsel-ralle-koerperkontakt-22s.mp4"
ORIGINAL = ROOT / "01_Original_Master" / "Original_Ralle_Wohnzimmer.mp4"
LIVING_ROOM = ASSETS / "backgrounds" / "living-room.jpg"
VOICE_MODEL = ROOT / "models" / "voice.onnx"
LINE = "Was ist das hier? Unterhaltung mit Körperkontakt?"
VOICE_START = 17.6
FONT_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

# Source timing: the restored clip is 7.93 s at 30 fps.
REAL_END = 9.3
TV_IN = 2.4
TV_OUT = 4.4
SUCTION = 8.1
PORTAL = 9.45


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _gauss(xx, yy, cx: float, cy: float, rx: float, ry: float):
    return np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))


def _alpha_crop(image: Image.Image) -> Image.Image:
    box = image.getbbox()
    return image.crop(box) if box else image


# ---------------------------------------------------------------------------
# source plates


@lru_cache(maxsize=1)
def original_frames() -> tuple[Image.Image, ...]:
    cap = cv2.VideoCapture(str(ORIGINAL))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open original: {ORIGINAL}")
    frames = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        frames.append(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
    cap.release()
    if not frames:
        raise RuntimeError(f"original has no frames: {ORIGINAL}")
    return tuple(frames)


def original_frame(t: float) -> Image.Image:
    frames = original_frames()
    idx = max(0, min(len(frames) - 1, round(t * 30.0)))
    return frames[idx]


def _realistic_canvas(raw: Image.Image) -> Image.Image:
    """Keep the whole 16:9 original, with a blurred copy filling the phone frame."""
    bg = cover(raw, OUT_SIZE, (0.5, 0.5)).filter(ImageFilter.GaussianBlur(34))
    bg = ImageEnhance.Brightness(bg).enhance(0.62)
    fg = raw.resize((OUT_SIZE[0], round(OUT_SIZE[0] * raw.height / raw.width)),
                    Image.Resampling.LANCZOS)
    canvas = bg.convert("RGBA")
    canvas.alpha_composite(fg.convert("RGBA"), (0, (OUT_SIZE[1] - fg.height) // 2))
    return canvas.convert("RGB")


@lru_cache(maxsize=1)
def room_base() -> Image.Image:
    img = cover(Image.open(LIVING_ROOM).convert("RGB"), OUT_SIZE, (0.50, 0.50))
    img = ImageEnhance.Color(img).enhance(1.04)
    img = ImageEnhance.Brightness(img).enhance(0.94)
    return img


@lru_cache(maxsize=1)
def mesh():
    return build_mesh(*character_texture("neutral").size)


def _tv_glow(image: Image.Image, t: float, strength: float = 1.0) -> Image.Image:
    arr = np.asarray(image.convert("RGB")).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h
    flicker = 0.76 + 0.16 * math.sin(t * 17.0) + 0.08 * math.sin(t * 41.0 + 1.3)
    glow = np.exp(-(((nx - 1.02) / 0.33) ** 2 + ((ny - 0.35) / 0.55) ** 2))
    arr += glow[:, :, None] * np.array([42, 100, 165], dtype=np.float32) * (0.55 + 0.55 * strength) * flicker
    scan = (np.sin(yy * 1.45 + t * 19.0) > 0.78).astype(np.float32) * 0.028
    arr += scan[:, :, None] * np.array([55, 105, 150], dtype=np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _vignette(image: Image.Image, amount: float = 0.32) -> Image.Image:
    arr = np.asarray(image.convert("RGB")).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    mask = np.clip(1.0 - amount * (nx * nx + ny * ny) ** 0.75, 0.25, 1.0)
    return Image.fromarray(np.clip(arr * mask[:, :, None], 0, 255).astype(np.uint8))


def _shake(image: Image.Image, dx: float, dy: float) -> Image.Image:
    if abs(dx) < 0.15 and abs(dy) < 0.15:
        return image
    out = Image.new("RGB", OUT_SIZE, (7, 5, 10))
    out.paste(image, (round(dx), round(dy)))
    return out


# ---------------------------------------------------------------------------
# realistic half


def realistic_frame(t: float) -> Image.Image:
    if t < TV_IN:
        src_t = t
    elif t < TV_OUT:
        src_t = TV_IN
    else:
        src_t = t - (TV_OUT - TV_IN)
    src_t = max(0.0, min(7.6, src_t))
    frame = _realistic_canvas(original_frame(src_t))
    frame = _tv_glow(frame, t, 0.7 + 0.3 * _smooth((t - 5.0) / 3.0))
    # A very small camera drift keeps the held plate alive without changing the room.
    drift = 4.0 * math.sin(t * 0.55)
    if abs(drift) > 0.1:
        frame = _shake(frame, drift, 1.2 * math.sin(t * 0.42 + 0.7))
    return atmosphere(frame, t, seed=round(t * 1000) + 101)


def _crt_screen(image: Image.Image) -> Image.Image:
    """Turn a clean cartoon plate into a believable CRT television insert."""
    w, h = image.size
    arr = np.asarray(image.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    scan = (np.sin(yy * 2.6) > 0.25).astype(np.float32) * 0.07
    arr *= (1.0 - scan[:, :, None])
    # Slight chromatic split, strongest at the edges.
    shift = np.clip((xx / w - 0.5) ** 2 * 5.0, 0, 2).astype(np.int32)
    red = np.roll(arr[:, :, 0], 1, axis=1)
    blue = np.roll(arr[:, :, 2], -1, axis=1)
    arr[:, :, 0] = (arr[:, :, 0] * 0.82 + red * 0.18)
    arr[:, :, 2] = (arr[:, :, 2] * 0.82 + blue * 0.18)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    screen = Image.fromarray(arr)
    # Curved glass vignette and a soft highlight.
    glass = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(glass)
    gd.rounded_rectangle((8, 8, w - 9, h - 9), radius=42, fill=255)
    glass = glass.filter(ImageFilter.GaussianBlur(3))
    black = Image.new("RGB", (w, h), (4, 3, 5))
    screen = Image.composite(screen, black, glass)
    highlight = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(highlight)
    hd.ellipse((-w * 0.18, -h * 0.38, w * 0.62, h * 0.45), fill=(255, 255, 255, 26))
    highlight = highlight.filter(ImageFilter.GaussianBlur(80))
    return Image.alpha_composite(screen.convert("RGBA"), highlight).convert("RGB")


def tv_show_frame(t: float) -> Image.Image:
    bg = room_base().copy().convert("RGBA")
    # Camera drift on the cartoon film inside the TV.
    p = _smooth((t - TV_IN) / (TV_OUT - TV_IN))
    drift = 10.0 * math.sin((t - TV_IN) * 1.9)
    bg = bg.transform(OUT_SIZE, Image.Transform.AFFINE,
                      (1.02, 0, -18 + drift, 0, 1.02, -12), resample=Image.Resampling.BICUBIC)
    bounce = 7.0 * math.sin((t - TV_IN) * 7.0)
    char = _cartoon_sprite("neutral", "a" if int(t * 8) % 3 else "e", 1010,
                           _tv_pose(t), angle=2.0 * math.sin(t * 4.0))
    x = 540 - char.width // 2
    y = 1760 - char.height + round(bounce)
    bg.alpha_composite(char, (x, y))
    screen = _crt_screen(bg.convert("RGB"))
    # Bezel: the insert is a television, not a floating cartoon.
    out = Image.new("RGB", OUT_SIZE, (7, 5, 8))
    sx, sy = 54, 38
    out.paste(screen.resize((OUT_SIZE[0] - 2 * sx, OUT_SIZE[1] - 2 * sy), Image.Resampling.LANCZOS), (sx, sy))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((sx - 20, sy - 20, OUT_SIZE[0] - sx + 20, OUT_SIZE[1] - sy + 20),
                        radius=54, outline=(36, 25, 24), width=18)
    d.rounded_rectangle((sx - 8, sy - 8, OUT_SIZE[0] - sx + 8, OUT_SIZE[1] - sy + 8),
                        radius=44, outline=(95, 67, 48), width=3)
    # Static glitch at the cut back to the room.
    if t > TV_OUT - 0.18:
        q = (t - (TV_OUT - 0.18)) / 0.18
        arr = np.asarray(out).astype(np.float32)
        rng = np.random.default_rng(88)
        noise = rng.normal(0, 36 * q, arr.shape[:2])[:, :, None]
        arr += noise
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return _vignette(atmosphere(out, t, seed=round(t * 1000) + 202), 0.20)


# ---------------------------------------------------------------------------
# suction and transition


def _suction_field(image: Image.Image, t: float) -> Image.Image:
    strength = _smooth((t - SUCTION) / 1.25) * 1.25
    arr = np.asarray(image.convert("RGBA"))
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Ralle's centre in the restored plate, pulled toward the TV at screen right.
    cx, cy = w * 0.44, h * 0.52
    tx, ty = w * 1.10, h * 0.34
    g = _gauss(xx, yy, cx, cy, w * 0.34, h * 0.38)
    dx = (tx - xx) * 0.20 * strength * g
    dy = (ty - yy) * 0.10 * strength * g
    # Horizontal speed streaks and a slow spiral around the pull.
    dx += strength * 40.0 * np.sin(yy / 38.0 + t * 18.0) * g
    dy += strength * 16.0 * np.cos(xx / 46.0 - t * 14.0) * g
    sx = np.clip(xx + dx, 0, w - 1).astype(np.float32)
    sy = np.clip(yy + dy, 0, h - 1).astype(np.float32)
    warped = cv2.remap(arr, sx, sy, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REFLECT, borderValue=(0, 0, 0, 0))
    out = Image.fromarray(warped, "RGBA")
    # Light streaks into the screen.
    d = ImageDraw.Draw(out, "RGBA")
    rng = np.random.default_rng(771)
    for _ in range(int(34 * strength)):
        y = rng.uniform(0.14, 0.92) * h
        x0 = rng.uniform(0.10, 0.55) * w
        x1 = x0 + rng.uniform(0.10, 0.55) * w
        a = int(rng.uniform(20, 80) * strength)
        d.line((x0, y, x1, y + rng.uniform(-30, 30)), fill=(205, 232, 255, a),
               width=rng.choice([1, 1, 2]))
    return out.convert("RGB")


def suction_frame(t: float) -> Image.Image:
    src = _realistic_canvas(original_frame(7.55))
    frame = _suction_field(src, t)
    frame = _tv_glow(frame, t, 1.4)
    # White-blue flash at the end of the pull.
    if t > PORTAL - 0.22:
        q = _smooth((t - (PORTAL - 0.22)) / 0.22)
        frame = Image.blend(frame, Image.new("RGB", OUT_SIZE, (240, 249, 255)), 0.82 * q)
    return _shake(atmosphere(frame, t, seed=round(t * 1000) + 303),
                  8.0 * math.sin(t * 55), 5.0 * math.sin(t * 47 + 0.4))


# ---------------------------------------------------------------------------
# cartoon mesh performance


def _tv_pose(t: float) -> GlassPose:
    j = dict(REST)
    sway = math.sin(t * 3.6) * 8.0
    j["head"] = (REST["head"][0] + sway, REST["head"][1] - 4 + 4 * math.sin(t * 5.1))
    j["neck"] = (REST["neck"][0] + sway * 0.35, REST["neck"][1] - 2)
    j["chest"] = (REST["chest"][0] - sway * 0.1, REST["chest"][1])
    wave = _smooth((t - TV_IN - 0.4) / 0.5)
    j["shoulder_r"] = (REST["shoulder_r"][0] + 18 * wave, REST["shoulder_r"][1] - 38 * wave)
    j["elbow_r"] = (REST["elbow_r"][0] + 55 * wave, REST["elbow_r"][1] - 90 * wave)
    j["hand_r"] = (REST["hand_r"][0] + 100 * wave, REST["hand_r"][1] - 180 * wave)
    return GlassPose(j, squash=1.0 + 0.018 * math.sin(t * 6.0))


def _flight_pose(t: float) -> GlassPose:
    j = dict(REST)
    flail = math.sin(t * 15.0)
    j["shoulder_l"] = (REST["shoulder_l"][0] - 40, REST["shoulder_l"][1] - 60)
    j["elbow_l"] = (REST["elbow_l"][0] - 100, REST["elbow_l"][1] - 120)
    j["hand_l"] = (REST["hand_l"][0] - 145, REST["hand_l"][1] - 220 + 18 * flail)
    j["shoulder_r"] = (REST["shoulder_r"][0] + 40, REST["shoulder_r"][1] - 50)
    j["elbow_r"] = (REST["elbow_r"][0] + 105, REST["elbow_r"][1] - 105)
    j["hand_r"] = (REST["hand_r"][0] + 150, REST["hand_r"][1] - 195 - 18 * flail)
    j["head"] = (REST["head"][0] - 8, REST["head"][1] - 12)
    j["neck"] = (REST["neck"][0] - 4, REST["neck"][1] - 6)
    return GlassPose(j, squash=0.92)


def _stand_pose(t: float) -> GlassPose:
    j = dict(REST)
    wobble = math.sin((t - 13.4) * 7.4) * math.exp(-max(0.0, t - 13.4) * 1.7)
    look = 0.0
    if 16.8 <= t < 18.8:
        look = 12.0 * _smooth((t - 16.8) / 0.6)
    j["head"] = (REST["head"][0] + 10 * wobble + look, REST["head"][1] - 7 * wobble)
    j["neck"] = (REST["neck"][0] + 4 * wobble + look * 0.3, REST["neck"][1] - 3 * wobble)
    j["chest"] = (REST["chest"][0] - look * 0.12, REST["chest"][1] + 1.2 * math.sin(t * 2.4))
    shrug = _smooth((t - 18.6) / 0.35) * (1.0 - _smooth((t - 19.8) / 0.5))
    j["shoulder_l"] = (REST["shoulder_l"][0] - 18 * shrug, REST["shoulder_l"][1] - 20 * shrug)
    j["elbow_l"] = (REST["elbow_l"][0] - 28 * shrug, REST["elbow_l"][1] - 38 * shrug)
    j["hand_l"] = (REST["hand_l"][0] - 38 * shrug, REST["hand_l"][1] - 62 * shrug)
    j["shoulder_r"] = (REST["shoulder_r"][0] + 18 * shrug, REST["shoulder_r"][1] - 20 * shrug)
    j["elbow_r"] = (REST["elbow_r"][0] + 28 * shrug, REST["elbow_r"][1] - 38 * shrug)
    j["hand_r"] = (REST["hand_r"][0] + 38 * shrug, REST["hand_r"][1] - 62 * shrug)
    return GlassPose(j, squash=1.0 + 0.03 * wobble)


def _viseme_at(t: float) -> str:
    data = _lipsync()
    for s, e, v in data:
        if s <= t < e:
            return v
    return "REST"


@lru_cache(maxsize=1)
def _lipsync() -> tuple[tuple[float, float, str], ...]:
    path = PROJECT / "voice" / "lipsync.json"
    if not path.is_file():
        return ()
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple((float(s["start"]), float(s["end"]), str(s["viseme"]).upper())
                 for s in data.get("visemes", []))


def _mouth_at(t: float) -> str | None:
    if t < VOICE_START - 0.1 or t > VOICE_START + 3.2:
        return None
    name = _viseme_at(t)
    return None if name in {"REST", ""} else name.lower()


@lru_cache(maxsize=48)
def _cartoon_texture(expression: str, mouth: str | None) -> Image.Image:
    return character_texture(expression, mouth)


def _cartoon_sprite(expression: str, mouth: str | None, height: int,
                    pose: GlassPose, angle: float = 0.0) -> Image.Image:
    tex = _cartoon_texture(expression, mouth)
    posed = deform(mesh(), pose)
    char = warp(tex, mesh(), posed)
    char = _alpha_crop(char)
    scale = height / max(1, char.height)
    char = char.resize((max(1, round(char.width * scale)), height), Image.Resampling.LANCZOS)
    if abs(angle) > 0.05:
        char = char.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    return char


def _portal_glow(frame: Image.Image, t: float, cx: float, cy: float, radius: float) -> Image.Image:
    out = frame.convert("RGBA")
    glow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    pulse = 0.85 + 0.15 * math.sin(t * 12.0)
    for i in range(7, 0, -1):
        rr = radius * (1.0 + i * 0.22) * pulse
        alpha = int(20 + 16 * (7 - i))
        d.ellipse((cx - rr, cy - rr * 0.72, cx + rr, cy + rr * 0.72),
                  fill=(80, 190, 255, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(26))
    out = Image.alpha_composite(out, glow)
    d = ImageDraw.Draw(out, "RGBA")
    for i in range(3):
        rr = radius * (0.75 + i * 0.16) * pulse
        d.ellipse((cx - rr, cy - rr * 0.72, cx + rr, cy + rr * 0.72),
                  outline=(220, 246, 255, 120 - i * 25), width=4 - i)
    return out.convert("RGB")


def cartoon_frame(t: float) -> Image.Image:
    bg = room_base().copy().convert("RGBA")
    portal_cx, portal_cy = 215, 790
    bg = _portal_glow(bg.convert("RGB"), t, portal_cx, portal_cy, 175).convert("RGBA")
    if t < 13.4:
        d = ImageDraw.Draw(bg, "RGBA")
        rng = np.random.default_rng(442)
        for _ in range(20):
            y = rng.uniform(0.32, 0.72) * OUT_SIZE[1]
            x0 = rng.uniform(0.02, 0.25) * OUT_SIZE[0]
            x1 = x0 + rng.uniform(0.18, 0.48) * OUT_SIZE[0]
            d.line((x0, y, x1, y + rng.uniform(-22, 22)),
                   fill=(205, 235, 255, int(rng.uniform(22, 58))), width=2)

    if 9.55 <= t < 9.6:
        char = _cartoon_sprite("neutral", "a", 390, GlassPose(dict(REST)), angle=-8.0)
        bg.alpha_composite(char, (portal_cx - char.width // 2, portal_cy - char.height // 2))
    elif 9.6 <= t < 12.0:
        p = _smooth((t - 9.6) / 2.25)
        height = int(170 + 700 * p)
        x = _lerp(230, 650, p)
        y = _lerp(700, 1230, p) - 240 * math.sin(p * math.pi)
        char = _cartoon_sprite("neutral", "a", height, _flight_pose(t),
                               angle=-32 + 60 * p + 7 * math.sin(t * 13))
        for k, (off, alpha) in enumerate(((-0.10, 38), (-0.05, 68))):
            ghost = char.copy()
            ghost.putalpha(ghost.getchannel("A").point(lambda v, a=alpha: int(v * a / 255)))
            bg.alpha_composite(ghost, (round(x - char.width / 2 - 42 * (k + 1)),
                                       round(y - char.height / 2)))
        bg.alpha_composite(char, (round(x - char.width / 2), round(y - char.height / 2)))

    elif 12.0 <= t < 13.55:
        # Flat on the couch, compressed by the impact, then a small rebound.
        hit = t - 12.0
        q = math.exp(-hit * 5.0)
        height = int(560 * (1.0 + 0.20 * q))
        char = _cartoon_sprite("sad", "a" if hit < 0.4 else None, height,
                               GlassPose(dict(REST), squash=1.0 + 0.16 * q),
                               angle=74.0 - 8.0 * q)
        cx, cy = 610, 1020
        shadow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.ellipse((cx - 250, cy + 90, cx + 250, cy + 150), fill=(12, 7, 5, 125))
        bg = Image.alpha_composite(bg, shadow.filter(ImageFilter.GaussianBlur(18)))
        bg.alpha_composite(char, (round(cx - char.width / 2), round(cy - char.height / 2)))
        dust = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        dd = ImageDraw.Draw(dust, "RGBA")
        rng = np.random.default_rng(991)
        fade = max(0.0, 1.0 - hit / 1.3)
        for _ in range(48):
            px = rng.uniform(390, 850)
            py = rng.uniform(900, 1240)
            rad = rng.uniform(8, 38) * fade
            dd.ellipse((px - rad, py - rad, px + rad, py + rad),
                       fill=(244, 215, 164, int(58 * fade)))
        bg = Image.alpha_composite(bg, dust.filter(ImageFilter.GaussianBlur(10)))
        if hit < 1.8:
            d = ImageDraw.Draw(bg, "RGBA")
            for i in range(3):
                ang = t * 5.0 + i * math.tau / 3
                sx = 610 + math.cos(ang) * 82
                sy = 890 + math.sin(ang) * 26
                pts = []
                for k in range(8):
                    a = k * math.pi / 4
                    rr = 16 if k % 2 == 0 else 6
                    pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
                d.polygon(pts, fill=(255, 222, 82, int(220 * max(0.0, 1.0 - hit / 1.8))))

    elif t >= 13.55:
        # Dazed sit -> wobbly stand -> spoken button; one continuous mesh body.
        rise = _smooth((t - 13.55) / 1.65)
        height = int(620 + 280 * rise)
        mouth = _mouth_at(t)
        angle = 66.0 * (1.0 - rise)
        char = _cartoon_sprite("neutral", mouth, height, _stand_pose(t), angle=angle)
        x = _lerp(610, 555, rise) - char.width // 2 + 10 * math.sin(t * 2.0)
        feet_y = int(1265 + 185 * rise)
        y = feet_y - char.height + round(10 * math.sin(t * 2.1))
        shadow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.ellipse((x + 80, feet_y - 22, x + char.width - 80, feet_y + 34),
                   fill=(12, 7, 5, int(80 + 40 * rise)))
        bg = Image.alpha_composite(bg, shadow.filter(ImageFilter.GaussianBlur(16)))
        bg.alpha_composite(char, (round(x), round(y)))

    # The coffee table is the foreground; Ralle stays behind it instead of
    # appearing to stand on the tabletop.
    fg = room_base().crop((0, 1410, OUT_SIZE[0], OUT_SIZE[1])).convert("RGBA")
    bg.alpha_composite(fg, (0, 1410))

    out = bg.convert("RGB")
    if 12.0 <= t < 12.12:
        out = Image.blend(out, Image.new("RGB", OUT_SIZE, (255, 250, 235)),
                          0.55 * (1 - (t - 12.0) / 0.12))
    if 12.05 <= t < 12.55:
        s = 12.0 * math.exp(-(t - 12.05) * 12)
        out = _shake(out, s * math.sin(t * 55), s * math.sin(t * 47 + 0.7))
    return atmosphere(out, t, seed=round(t * 1000) + 404)

def portal_transition(t: float) -> Image.Image:
    p = _smooth((t - (PORTAL - 0.25)) / 0.55)
    real = suction_frame(t)
    cart = cartoon_frame(max(9.55, t))
    w, h = OUT_SIZE
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - w * 0.52) / (w * 0.52), (yy - h * 0.48) / (h * 0.55))
    edge = 0.05 + 1.35 * p
    mask = np.clip((edge - r) / 0.05, 0, 1)
    mask = Image.fromarray((mask * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(4))
    out = Image.composite(cart, real, mask)
    d = ImageDraw.Draw(out, "RGBA")
    for i in range(5):
        rr = 100 + 900 * p - i * 22
        d.ellipse((w * 0.52 - rr, h * 0.48 - rr * 0.8,
                   w * 0.52 + rr, h * 0.48 + rr * 0.8),
                  outline=(230, 248, 255, int((100 - i * 16) * (1 - p * 0.3))), width=3)
    return atmosphere(out, t, seed=round(t * 1000) + 505)


def end_card(t: float) -> Image.Image:
    p = _smooth((t - 21.1) / 0.55)
    bg = room_base().filter(ImageFilter.GaussianBlur(16))
    bg = ImageEnhance.Brightness(bg).enhance(0.30)
    out = bg.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    d.rectangle((0, 0, *OUT_SIZE), fill=(6, 5, 10, int(120 * p)))
    tf = ImageFont.truetype(str(FONT_BOLD), 96)
    sf = ImageFont.truetype(str(FONT_BOLD), 34)
    lf = ImageFont.truetype(str(FONT), 26)
    rows = (("WILDWECHSEL FM", tf, 390, (244, 236, 217)),
            ("KÖRPERKONTAKT", sf, 510, (242, 201, 76)),
            ("Original Ralle · lokal produziert", lf, 575, (210, 195, 175)))
    for text, font, y, col in rows:
        box = d.textbbox((0, 0), text, font=font)
        x = (OUT_SIZE[0] - (box[2] - box[0])) // 2
        d.text((x + 4, y + 5), text, font=font, fill=(0, 0, 0, int(150 * p)))
        d.text((x, y), text, font=font, fill=(*col, int(255 * p)))
    return atmosphere(out.convert("RGB"), t, seed=round(t * 1000) + 606)


def frame_at(t: float) -> Image.Image:
    t = max(0.0, min(DURATION - 0.001, t))
    if t < TV_IN:
        return realistic_frame(t)
    if t < TV_OUT:
        return tv_show_frame(t)
    if t < SUCTION:
        return realistic_frame(t)
    if t < PORTAL - 0.25:
        return suction_frame(t)
    if t < PORTAL + 0.30:
        return portal_transition(t)
    if t < 21.1:
        return cartoon_frame(t)
    return end_card(t)


# ---------------------------------------------------------------------------
# sound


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
    a0, a1, h1, r1 = start, start + attack, start + attack + hold, start + attack + hold + release
    env[(t >= a0) & (t < a1)] = (t[(t >= a0) & (t < a1)] - a0) / max(1e-4, attack)
    env[(t >= a1) & (t < h1)] = 1.0
    env[(t >= h1) & (t < r1)] = 1.0 - (t[(t >= h1) & (t < r1)] - h1) / max(1e-4, release)
    return env


def _score(rate: int, duration: float) -> np.ndarray:
    n = round(rate * duration)
    t = np.arange(n) / rate
    out = np.zeros(n, dtype=np.float32)
    # Warm living-room pad, then a nervous pulse during the pull.
    warm = _env(n, rate, 0.0, 0.8, 6.8, 0.8)
    for f, a in ((110.0, 0.020), (164.81, 0.014), (220.0, 0.010), (329.63, 0.005)):
        out += a * warm * np.sin(2 * math.pi * f * t)
    # Tiny cartoon-show melody behind the TV cutaway.
    tv = _env(n, rate, TV_IN, 0.10, 1.7, 0.20)
    for i, f in enumerate((523.25, 659.25, 783.99, 659.25, 523.25, 392.0)):
        st = TV_IN + 0.05 + i * 0.27
        local = ((t >= st) & (t < st + 0.16)).astype(np.float32)
        out += 0.018 * tv * local * np.sin(2 * math.pi * f * t)
    tension = _env(n, rate, 7.9, 0.5, 1.4, 0.3)
    pulse = (np.sin(2 * math.pi * 2.2 * t) > 0.84).astype(np.float32)
    out += 0.026 * tension * pulse * np.sin(2 * math.pi * 55 * t)
    rise = _env(n, rate, 8.4, 0.2, 1.0, 0.2)
    out += 0.014 * rise * np.sin(2 * math.pi * (180 + 420 * np.clip((t - 8.4) / 1.2, 0, 1)) * t)
    # Impact hit.
    hit = _env(n, rate, 12.0, 0.005, 0.03, 1.2)
    out += 0.18 * hit * np.sin(2 * math.pi * 46 * t) * np.exp(-np.maximum(0, t - 12.0) * 3.0)
    # Playful bass after the stand; the spoken button sits above it.
    play = _env(n, rate, 15.4, 0.3, 5.2, 0.7)
    bass = np.zeros(n, dtype=np.float32)
    for i, f in enumerate((55.0, 65.41, 73.42, 55.0, 65.41, 82.41)):
        st = 15.6 + i * 0.95
        local = ((t >= st) & (t < st + 0.36)).astype(np.float32)
        bass += local * np.sin(2 * math.pi * f * t)
    out += 0.022 * play * bass
    # Resolve.
    end = _env(n, rate, 21.0, 0.6, 0.7, 0.4)
    for f, a in ((110.0, 0.015), (164.81, 0.010), (220.0, 0.007), (277.18, 0.004)):
        out += a * end * np.sin(2 * math.pi * f * t)
    return out.astype(np.float32)


def _sfx(rate: int, duration: float) -> np.ndarray:
    n = round(rate * duration)
    t = np.arange(n) / rate
    rng = np.random.default_rng(20261209)
    out = np.zeros(n, dtype=np.float32)
    out += 0.004 * np.sin(2 * math.pi * 60 * t) + 0.002 * np.sin(2 * math.pi * 120 * t)
    out += 0.0025 * rng.normal(0, 1, n).astype(np.float32)
    # TV static in the cutaway.
    tv_env = _env(n, rate, TV_IN, 0.10, 1.7, 0.20)
    static = np.diff(rng.normal(0, 1, n).astype(np.float32), prepend=0)
    out += 0.028 * tv_env * static
    # Suction whine and air.
    suck = _env(n, rate, 8.15, 0.4, 0.9, 0.35)
    out += 0.070 * suck * np.sin(2 * math.pi * (65 + 150 * np.clip((t - 8.15) / 1.3, 0, 1)) * t)
    whoosh = _env(n, rate, 9.15, 0.05, 0.10, 0.35)
    out += 0.16 * whoosh * np.diff(rng.normal(0, 1, n).astype(np.float32), prepend=0)
    # Crash.
    hit = _env(n, rate, 12.0, 0.004, 0.03, 0.90)
    out += 0.46 * hit * np.sin(2 * math.pi * 44 * t) * np.exp(-np.maximum(0, t - 12.0) * 5.0)
    out += 0.17 * hit * rng.normal(0, 1, n).astype(np.float32)
    creak = _env(n, rate, 12.08, 0.02, 0.24, 0.50)
    out += 0.042 * creak * np.sin(2 * math.pi * (170 + 28 * np.sin(2 * math.pi * 2.2 * t)) * t)
    # Dizzy twinkle and spring.
    tw = _env(n, rate, 12.3, 0.2, 1.2, 0.4)
    out += 0.022 * tw * np.sin(2 * math.pi * (1200 + 150 * np.sin(2 * math.pi * 3.0 * t)) * t)
    spring = _env(n, rate, 15.2, 0.03, 0.08, 0.25)
    out += 0.045 * spring * np.sin(2 * math.pi * (150 + 380 * np.clip((t - 15.2) / 0.2, 0, 1)) * t)
    return out.astype(np.float32)


def build_voice(force: bool = False) -> dict:
    voice_dir = PROJECT / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    meta = voice_dir / "lipsync.json"
    raw = voice_dir / "voice.wav"
    if meta.is_file() and raw.is_file() and not force:
        return json.loads(meta.read_text(encoding="utf-8"))
    from tools.lipsync_de import build_timeline
    return build_timeline([LINE], voice_dir, model=VOICE_MODEL, intro=VOICE_START, total=DURATION)


def build_audio(force: bool = False) -> Path:
    mix_path = PROJECT / "mix.wav"
    if mix_path.is_file() and not force:
        return mix_path
    build_voice(force=force)
    voice_dir = PROJECT / "voice"
    raw = voice_dir / "voice.wav"
    fx = voice_dir / "voice-fx.wav"
    af = ("highpass=f=80,lowpass=f=9000,equalizer=f=2400:t=q:w=1.4:g=1.2,"
          "acompressor=threshold=-20dB:ratio=4:attack=5:release=150,"
          "loudnorm=I=-16:TP=-1.5:LRA=8")
    subprocess.run([_ffmpeg(), "-y", "-nostdin", "-i", str(raw), "-af", af,
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(fx)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rate = 48000
    n = round(DURATION * rate)
    voice, vrate = _wav_read(fx)
    voice = _resample(voice, vrate, rate)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    bed = _score(rate, DURATION)
    sfx = _sfx(rate, DURATION)
    t = np.arange(n) / rate
    speech = (t >= VOICE_START - 0.1) & (t <= VOICE_START + 3.1)
    duck = np.ones(n, dtype=np.float32)
    duck[speech] = 0.38
    mix = voice * 1.0 + bed * duck + sfx
    left = mix + 0.07 * bed
    right = mix - 0.07 * bed
    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo *= min(1.0, 0.92 / peak)
    _write_wav(mix_path, stereo, rate)
    return mix_path


# ---------------------------------------------------------------------------
# render / CLI


def render(force: bool = False, preview: bool = False) -> Path:
    frames_dir = PROJECT / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    build_audio(force=force)
    total = int(round(DURATION * FPS))
    if force or preview:
        for i in range(total):
            frame_at(i / FPS).save(frames_dir / f"frame_{i:05d}.png")
            if i % 24 == 0:
                print(f"frame {i + 1}/{total}", flush=True)
    if preview:
        return frames_dir
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [_ffmpeg(), "-y", "-nostdin", "-framerate", str(FPS),
           "-i", str(frames_dir / "frame_%05d.png"), "-i", str(PROJECT / "mix.wav"),
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-shortest", "-movflags", "+faststart", str(OUTPUT)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return OUTPUT


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=float, default=None)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--audio", action="store_true")
    args = parser.parse_args(argv)
    if args.audio:
        print(build_audio(force=args.force))
    elif args.still is not None:
        PROJECT.mkdir(parents=True, exist_ok=True)
        build_audio(force=args.force)
        path = PROJECT / f"still-{args.still:.2f}.jpg"
        frame_at(args.still).save(path, quality=93)
        print(path)
    elif args.render:
        print(render(force=True))
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
