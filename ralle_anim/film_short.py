"""Ralle - "Durch die Mattscheibe" (24 s short film candidate).

Production rules:
  * only the approved raster drawings under assets/ralle are used for Ralle;
  * the realistic plate is continuous and is deformed as one image, never as
    a cut-out puppet;
  * the cartoon body is one continuous drawing on a weighted 2D mesh;
  * no paid API, cloud render or generated character design.

The sequence is deliberately edited like a short film: a held realistic
opening, a silent "what was that?" beat, a physical pull, a transform, an
impact, a recovery, a spoken button and a short end card.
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
DURATION = 24.0
PROJECT = ROOT / "productions" / "ralle-tv-portal-film"
OUTPUT = ROOT / "output" / "wildwechsel-ralle-durch-die-mattscheibe-24s.mp4"
TIKTOK = ROOT / "output" / "wildwechsel-ralle-durch-die-mattscheibe-tiktok.mp4"
YOUTUBE = ROOT / "output" / "wildwechsel-ralle-durch-die-mattscheibe-youtube.mp4"

REAL = ASSETS / "realistic" / "07_Realistisch_Couch_Original.jpg"
ROOM = ASSETS / "backgrounds" / "living-room.jpg"
COUCH = ASSETS / "poses" / "pose-couch.png"
IDLE = ASSETS / "poses" / "pose-idle.png"
RUN = ASSETS / "poses" / "pose-run.png"
WAVE = ASSETS / "poses" / "pose-wave.png"
VOICE_MODEL = ROOT / "models" / "voice.onnx"

LINE = "Na super. Jetzt bin ich auch noch gezeichnet."
VOICE_START = 14.2
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FONT_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

# ---------------------------------------------------------------------------
# small helpers


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _alpha_crop(image: Image.Image) -> Image.Image:
    box = image.getbbox()
    return image.crop(box) if box else image


def _fit(image: Image.Image, height: int) -> Image.Image:
    image = _alpha_crop(image)
    scale = height / max(1, image.height)
    return image.resize((max(1, round(image.width * scale)), height), Image.Resampling.LANCZOS)


def _shadow(width: int, height: int = 110, alpha: int = 110) -> Image.Image:
    shadow = Image.new("RGBA", (width + 140, height + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(shadow)
    d.ellipse((18, 8, shadow.width - 18, height), fill=(0, 0, 0, alpha))
    return shadow.filter(ImageFilter.GaussianBlur(20))


def _shake(image: Image.Image, dx: float, dy: float) -> Image.Image:
    if abs(dx) < 0.15 and abs(dy) < 0.15:
        return image
    out = Image.new("RGB", OUT_SIZE, (7, 5, 10))
    out.paste(image, (round(dx), round(dy)))
    return out


def _drop_shadow(frame: Image.Image, sprite: Image.Image, pos: tuple[int, int],
                 width: int, y: int) -> None:
    shadow = _shadow(width)
    frame.alpha_composite(shadow, ((OUT_SIZE[0] - shadow.width) // 2, y))


@lru_cache(maxsize=1)
def real_base() -> Image.Image:
    img = cover(Image.open(REAL).convert("RGB"), OUT_SIZE, (0.5, 0.45))
    # lift the shadows a touch; the approved plate is already graded for the
    # warm late-afternoon room.
    img = ImageEnhance.Color(img).enhance(1.05)
    return img


@lru_cache(maxsize=1)
def room_base() -> Image.Image:
    img = cover(Image.open(ROOM).convert("RGB"), OUT_SIZE, (0.5, 0.5))
    return img


@lru_cache(maxsize=1)
def couch_pose() -> Image.Image:
    return _alpha_crop(Image.open(COUCH).convert("RGBA"))


@lru_cache(maxsize=1)
def idle_pose() -> Image.Image:
    return _alpha_crop(Image.open(IDLE).convert("RGBA"))


@lru_cache(maxsize=1)
def run_pose() -> Image.Image:
    return _alpha_crop(Image.open(RUN).convert("RGBA"))


@lru_cache(maxsize=1)
def wave_pose() -> Image.Image:
    return _alpha_crop(Image.open(WAVE).convert("RGBA"))


@lru_cache(maxsize=1)
def mesh() -> object:
    tex = character_texture("neutral")
    return build_mesh(*tex.size)


# ---------------------------------------------------------------------------
# continuous-image warps

def _field(shape: tuple[int, int], fn) -> tuple[np.ndarray, np.ndarray]:
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = fn(xx, yy)
    return dx.astype(np.float32), dy.astype(np.float32)


def _remap(image: Image.Image, dx: np.ndarray, dy: np.ndarray, mode: int = cv2.INTER_LINEAR) -> Image.Image:
    arr = np.asarray(image.convert("RGBA"))
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    out = cv2.remap(arr, xx + dx, yy + dy, mode,
                    borderMode=cv2.BORDER_REFLECT, borderValue=(0, 0, 0, 0))
    return Image.fromarray(out, "RGBA")


def _gauss(xx, yy, cx: float, cy: float, rx: float, ry: float):
    return np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))


def real_frame(t: float) -> Image.Image:
    """The approved realistic plate, animated as one continuous image."""
    w, h = OUT_SIZE
    breath = math.sin(t * 2.1)
    # head coordinates in the vertical crop; he is looking down/right.
    hx, hy = 700.0, 500.0
    # 0-2.0: almost still, only breathing and a tiny head drift.
    notice = _smooth((t - 1.75) / 0.55)
    lean_back = _smooth((t - 2.55) / 0.55)
    pull = _smooth((t - 3.85) / 1.55)
    struggle = math.sin((t - 4.4) * 8.2) * _smooth((t - 4.3) / 0.4) * (1.0 - _smooth((t - 5.7) / 0.4))

    def field(xx, yy):
        g_head = _gauss(xx, yy, hx, hy, 300, 300)
        g_body = _gauss(xx, yy, 640, 1020, 440, 560)
        g_arm = _gauss(xx, yy, 870, 1130, 270, 220)
        g_hip = _gauss(xx, yy, 570, 1320, 300, 240)
        dx = 2.2 * breath * g_head
        dy = -3.0 * breath * g_body - 1.2 * breath * g_head
        # "Was war das?" - the head turns toward the off-screen TV.
        dx += 15.0 * notice * g_head
        dy += -6.0 * notice * g_head
        # He recoils away from the set before the force wins.
        dx -= 13.0 * lean_back * g_body
        dy += 4.0 * lean_back * g_body
        # Physical tug-of-war.  The field is wide: the couch fabric and the
        # jacket stretch together instead of breaking at a cut-out edge.
        dx += (58.0 * pull + 12.0 * struggle) * g_body
        dx += (38.0 * pull) * g_head
        dx += (45.0 * pull) * g_arm
        dy += (16.0 * pull) * g_hip
        dy += 8.0 * pull * g_body
        # Late suction: a soft pinch toward the screen at the right edge.
        pinch = _smooth((t - 5.5) / 1.1)
        cx, cy = w * 1.15, h * 0.25
        r = np.hypot(xx - cx, yy - cy)
        fall = np.exp(-r / 950.0)
        scale = 1.0 + 0.30 * pinch * fall
        dx += (cx + (xx - cx) * scale - xx) * pinch
        dy += (cy + (yy - cy) * scale - yy) * pinch
        return dx, dy

    dx, dy = _field((h, w), field)
    image = _remap(real_base(), dx, dy).convert("RGB")
    image = _tv_light(image, t, pull)
    image = _particles(image, t, 0.35 + 0.65 * pull)
    # handheld tension, then a hard hit at the portal
    shake = _smooth((t - 3.8) / 0.6)
    dxs = shake * (7.0 + 10.0 * pull) * math.sin(t * 43)
    dys = shake * (5.0 + 7.0 * pull) * math.sin(t * 37 + 1.1)
    image = _shake(image, dxs, dys)
    # short white-hot flash as the screen takes him
    flash = _smooth((t - 6.25) / 0.12) * (1.0 - _smooth((t - 6.62) / 0.18))
    if flash > 0:
        image = Image.blend(image, Image.new("RGB", OUT_SIZE, (255, 248, 230)), flash * 0.85)
    return atmosphere(image, t, seed=round(t * 1000) + 11)


def _tv_light(image: Image.Image, t: float, strength: float) -> Image.Image:
    arr = np.asarray(image).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h
    flicker = 0.68 + 0.22 * math.sin(t * 14.0) + 0.10 * math.sin(t * 33.0 + 1.7)
    glow = np.exp(-(((nx - 1.02) / 0.42) ** 2 + ((ny - 0.26) / 0.65) ** 2))
    arr += glow[:, :, None] * np.array([40, 95, 155], dtype=np.float32) * (0.85 + 0.85 * strength) * flicker
    scan = (np.sin(yy * 1.25 + t * 18.0) > 0.76).astype(np.float32) * 0.035
    arr += scan[:, :, None] * np.array([60, 110, 160], dtype=np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _particles(image: Image.Image, t: float, amount: float) -> Image.Image:
    if amount <= 0.01:
        return image
    out = image.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    rng = np.random.default_rng(9012)
    for _ in range(int(26 * amount)):
        phase = rng.random()
        speed = 0.25 + 1.1 * rng.random()
        p = (phase + t * speed) % 1.0
        x = (1.0 - p) * (OUT_SIZE[0] * 0.98) - 80
        y = rng.uniform(0.08, 0.85) * OUT_SIZE[1] + math.sin(t * 4 + phase * 8) * 20
        r = 1.5 + 3.5 * p
        alpha = int(14 + 46 * p)
        col = (215, 235, 255, alpha) if rng.random() > 0.25 else (255, 188, 104, alpha)
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    out = out.filter(ImageFilter.GaussianBlur(0.6))
    return out.convert("RGB")


# ---------------------------------------------------------------------------
# portal / flight / impact

def _portal_cartoon(t: float) -> Image.Image:
    """Ralle bursts out of the screen in the cartoon world."""
    bg = room_base().copy().convert("RGBA")
    # soft portal spill, no hard ellipse stickers
    glow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-180, 1080, 1260, 2240), fill=(50, 170, 255, 95))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    bg = Image.alpha_composite(bg, glow)
    p = _smooth((t - 6.6) / 1.1)
    sprite = idle_pose()
    sprite = _fit(sprite, int(520 + 210 * p))
    # Keep the head readable: a fast comic tilt, not an unreadable full spin.
    angle = -16.0 + 34.0 * p + 6.0 * math.sin(t * 8.0)
    sprite = sprite.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    x = 540 - sprite.width // 2 - 40 * math.sin(p * math.pi)
    y = 1160 - 660 * p
    frame = bg
    frame.alpha_composite(sprite, (round(x), round(y)))
    d = ImageDraw.Draw(frame, "RGBA")
    for i in range(24):
        a = i / 24 * math.tau + 0.2
        r0 = 190 + 70 * math.sin(i * 2.3 + t * 7)
        r1 = 1000 + 180 * math.sin(i * 1.4 + t * 5)
        x0, y0 = 540 + math.cos(a) * r0, 1450 + math.sin(a) * r0
        x1, y1 = 540 + math.cos(a) * r1, 1450 + math.sin(a) * r1
        d.line((x0, y0, x1, y1), fill=(220, 242, 255, int(55 * p)), width=2)
    flash = _smooth((t - 7.25) / 0.12) * (1.0 - _smooth((t - 7.5) / 0.15))
    if flash > 0:
        frame = Image.blend(frame.convert("RGB"), Image.new("RGB", OUT_SIZE, (255, 250, 235)), flash * 0.8).convert("RGBA")
    return frame.convert("RGB")

def portal_frame(t: float) -> Image.Image:
    p = _smooth((t - 6.45) / 0.85)
    real = real_frame(min(t, 6.7))
    cartoon = _portal_cartoon(t)
    # radial ink wipe: the picture is replaced from the centre out.
    w, h = OUT_SIZE
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - 540) / 540, (yy - 980) / 980)
    edge = 0.10 + 1.35 * p
    mask = np.clip((edge - r) / 0.045, 0, 1)
    mask = (mask * 255).astype(np.uint8)
    mask_img = Image.fromarray(mask, "L").filter(ImageFilter.GaussianBlur(3))
    out = Image.composite(cartoon, real, mask_img)
    # CRT lines and a hand-inked ring around the tear.
    arr = np.asarray(out).astype(np.float32)
    scan = (np.sin(yy * 1.4 + t * 30) > 0.70).astype(np.float32) * (0.10 * (1.0 - p))
    arr += scan[:, :, None] * np.array([20, 60, 100], dtype=np.float32)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out, "RGBA")
    rr = 120 + 1100 * p
    for i in range(4):
        d.ellipse((540 - rr + i * 18, 980 - rr * 0.9 + i * 16, 540 + rr - i * 18, 980 + rr * 0.9 - i * 16),
                  outline=(238, 246, 255, int((100 - i * 18) * (1 - p * 0.3))), width=3 + i * 2)
    return atmosphere(out, t, seed=round(t * 1000) + 22)


# ---------------------------------------------------------------------------
# cartoon couch / performance

def _couch_canvas(scale: float = 1.16) -> tuple[Image.Image, int, int]:
    sprite = couch_pose()
    height = round(OUT_SIZE[1] * 0.56 * scale)
    sprite = _fit(sprite, height)
    x = (OUT_SIZE[0] - sprite.width) // 2
    y = 1880 - sprite.height
    return sprite, x, y


def couch_frame(t: float) -> Image.Image:
    bg = room_base().copy().convert("RGBA")
    # darken the room behind the close impact; the couch drawing supplies the sofa.
    bg = ImageEnhance.Brightness(bg).enhance(0.72)
    d = ImageDraw.Draw(bg, "RGBA")
    d.rectangle((0, 0, 1080, 1920), fill=(10, 6, 16, 30))
    sprite, x, y = _couch_canvas(1.18)
    # impact compression, then a small secondary bounce
    hit = t - 7.75
    squash = 1.0 + 0.11 * math.exp(-max(0.0, hit) * 8.0) * (1.0 if hit >= 0 else 0.0)
    if 7.55 <= t < 8.3:
        sprite = sprite.resize((round(sprite.width * squash), round(sprite.height / squash)),
                              Image.Resampling.LANCZOS)
        x = (OUT_SIZE[0] - sprite.width) // 2
        y = 1880 - sprite.height
    # cap lag: nudge the top-left crown after the body stops
    cap_dx = 10.0 * math.exp(-max(0.0, hit) * 4.0) * math.sin(max(0.0, hit) * 24)
    if abs(cap_dx) > 0.2:
        w, h = sprite.size
        arr = np.asarray(sprite).copy()
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        g = _gauss(xx, yy, w * 0.24, h * 0.13, w * 0.20, h * 0.15)
        sx = np.clip(xx - cap_dx * g, 0, w - 1).astype(np.float32)
        arr = cv2.remap(arr, sx, yy.astype(np.float32), cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        sprite = Image.fromarray(arr, "RGBA")
    # portal light spilling from below
    glow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-220, 1300, 1300, 2280), fill=(40, 150, 255, 32))
    glow = glow.filter(ImageFilter.GaussianBlur(100))
    bg = Image.alpha_composite(bg, glow)
    top = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    td.ellipse((-300, -500, 1380, 980), fill=(255, 165, 80, 34))
    top = top.filter(ImageFilter.GaussianBlur(140))
    bg = Image.alpha_composite(bg, top)
    bg.alpha_composite(sprite, (x, y))
    # dust and impact debris
    if 7.55 <= t < 9.4:
        q = max(0.0, 1.0 - (t - 7.55) / 1.85)
        dust = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        dd = ImageDraw.Draw(dust, "RGBA")
        rng = np.random.default_rng(551)
        for _ in range(46):
            px = rng.uniform(120, 960)
            py = rng.uniform(1300, 1820)
            rad = rng.uniform(7, 34) * q
            dd.ellipse((px - rad, py - rad, px + rad, py + rad),
                       fill=(244, 210, 154, int(62 * q)))
        dust = dust.filter(ImageFilter.GaussianBlur(9))
        bg = Image.alpha_composite(bg, dust)
        bg.alpha_composite(sprite, (x, y))
    # dizzy stars after the hit
    if 8.1 <= t < 10.0:
        q = _smooth((t - 8.1) / 0.35) * (1.0 - _smooth((t - 9.6) / 0.4))
        star = ImageDraw.Draw(bg, "RGBA")
        for i in range(3):
            ang = t * 4.2 + i * math.tau / 3
            sx = 470 + math.cos(ang) * 120
            sy = 780 + math.sin(ang) * 38
            r = 20
            pts = []
            for k in range(8):
                a = k * math.pi / 4
                rr = r if k % 2 == 0 else r * 0.42
                pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
            star.polygon(pts, fill=(255, 220, 80, int(220 * q)), outline=(80, 45, 20, int(220 * q)))
    out = bg.convert("RGB")
    if 7.55 <= t < 7.72:
        flash = (1.0 - _smooth((t - 7.55) / 0.15)) * 0.62
        out = Image.blend(out, Image.new("RGB", OUT_SIZE, (255, 248, 232)), flash)
    if 7.75 <= t < 8.25:
        hit_shake = 13.0 * math.exp(-(t - 7.75) * 11.0)
        out = _shake(out, hit_shake * math.sin(t * 51), hit_shake * math.sin(t * 43 + 0.7))
    return atmosphere(out, t, seed=round(t * 1000) + 33)


# ---------------------------------------------------------------------------
# standing mesh performance

def _jaw(texture: Image.Image, mouth: float, wide: float = 0.0) -> Image.Image:
    """Deform the drawn muzzle as one surface.

    Negative closes the open smile; positive opens it.  This is a skin
    deformation of the approved drawing, not a pasted mouth sprite.
    """
    if abs(mouth) < 0.03 and wide <= 0.02:
        return texture
    arr = np.asarray(texture)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = 600.0, 420.0
    rx, ry = 180.0, 120.0
    g = _gauss(xx, yy, cx, cy, rx, ry)
    dy = mouth * 55.0 * g
    dx = (mouth * 8.0 + wide * 12.0) * g * (xx - cx) / rx
    out = cv2.remap(arr, (xx + dx).astype(np.float32), (yy + dy).astype(np.float32),
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return Image.fromarray(out, "RGBA")


# signed mouth value: negative closes the open smile, positive opens it
VIS_MOUTH = {"REST": -0.90, "M": -0.95, "F": -0.55, "L": -0.20, "I": 0.05,
             "E": 0.38, "O": 0.72, "U": 0.62, "A": 0.92}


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


def _speak_amount(t: float) -> float:
    if t < VOICE_START - 0.15 or t > VOICE_START + 2.9:
        return -0.88 + 0.02 * math.sin(t * 2.2)
    name = _viseme_at(t)
    return VIS_MOUTH.get(name, -0.85)


def _pose_for_t(t: float) -> GlassPose:
    j = dict(REST)
    # lifecycle offsets; ease-in/ease-out, never a slide-show crossfade.
    wobble = math.sin((t - 10.0) * 7.0) * math.exp(-max(0.0, t - 10.0) * 2.3) * _smooth((t - 10.0) / 0.25)
    look = 0.0
    if 11.4 <= t < 13.4:
        look = math.sin((t - 11.4) * 3.2) * 13.0
    elif 17.0 <= t < 19.6:
        look = -10.0 * _smooth((t - 17.0) / 0.6) + 4.0 * _smooth((t - 19.0) / 0.5)
    head_dx = 10.0 * wobble + look
    head_dy = -8.0 * wobble + 3.0 * math.sin(t * 2.2)
    j["head"] = (REST["head"][0] + head_dx, REST["head"][1] + head_dy)
    j["neck"] = (REST["neck"][0] + head_dx * 0.35, REST["neck"][1] + head_dy * 0.25)
    # body counterweight
    j["chest"] = (REST["chest"][0] - head_dx * 0.10, REST["chest"][1] + 1.5 * math.sin(t * 2.2))
    # shrug/annoyed beat at 18.4
    shrug = _smooth((t - 18.3) / 0.35) * (1.0 - _smooth((t - 19.3) / 0.5))
    if shrug > 0:
        j["shoulder_r"] = (REST["shoulder_r"][0], REST["shoulder_r"][1] - 14 * shrug)
        j["shoulder_l"] = (REST["shoulder_l"][0], REST["shoulder_l"][1] - 12 * shrug)
        j["hand_l"] = (REST["hand_l"][0] - 30 * shrug, REST["hand_l"][1] - 24 * shrug)
        j["hand_r"] = (REST["hand_r"][0] + 30 * shrug, REST["hand_r"][1] - 24 * shrug)
    # landing wobble
    squash = 1.0 + 0.035 * wobble
    return GlassPose(j, squash=squash)


@lru_cache(maxsize=24)
def _standing_texture(mouth: float, wide: float = 0.0) -> Image.Image:
    tex = character_texture("neutral")
    return _jaw(tex, mouth, wide)


def standing_frame(t: float, close: bool = False) -> Image.Image:
    bg = room_base().copy()
    if close:
        bg = bg.filter(ImageFilter.GaussianBlur(18))
        bg = ImageEnhance.Brightness(bg).enhance(0.55)
        # keep the window/lava lamp as out-of-focus colour, not a fake zoom
        bg = ImageEnhance.Color(bg).enhance(0.9)
    else:
        bg = ImageEnhance.Brightness(bg).enhance(0.82)
    bg = bg.convert("RGBA")
    mouth = _speak_amount(t)
    wide = 0.25 * max(0.0, mouth)
    tex = _standing_texture(round(mouth, 2), round(wide, 2))
    posed = deform(mesh(), _pose_for_t(t))
    char = warp(tex, mesh(), posed)
    if close:
        char = char.resize((round(char.width * 2.05), round(char.height * 2.05)), Image.Resampling.LANCZOS)
        # crop around the face and upper body, keeping the eyes on the upper third
        left = max(0, (char.width - OUT_SIZE[0]) // 2)
        top = 8
        char = char.crop((left, top, left + OUT_SIZE[0], top + OUT_SIZE[1]))
        pos = (0, 0)
    else:
        height = 1460
        char = char.resize((round(char.width * height / char.height), height), Image.Resampling.LANCZOS)
        pos = ((OUT_SIZE[0] - char.width) // 2, 1880 - char.height)
        _drop_shadow(bg, char, pos, char.width, 1805)
    bg.alpha_composite(char, pos)
    out = bg.convert("RGB")
    if 10.02 <= t < 10.16:
        flash = (1.0 - _smooth((t - 10.02) / 0.12)) * 0.55
        out = Image.blend(out, Image.new("RGB", OUT_SIZE, (255, 248, 232)), flash)
    # tiny handheld camera; not a substitute for animation
    out = _shake(out, 2.0 * math.sin(t * 0.8), 1.4 * math.sin(t * 0.63 + 0.5))
    return atmosphere(out, t, seed=round(t * 1000) + 44)


def wave_frame(t: float) -> Image.Image:
    """Final wave as an approved pose-to-pose sprite with a real camera move."""
    bg = room_base().copy().convert("RGBA")
    push = _smooth((t - 19.4) / 1.9)
    sprite = _fit(wave_pose(), int(760 + 230 * push))
    x = (OUT_SIZE[0] - sprite.width) // 2 + round(10 * math.sin(t * 1.7))
    y = 1890 - sprite.height + round(6 * math.sin(t * 3.1))
    shadow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse((x + 70, 1760, x + sprite.width - 70, 1850), fill=(20, 8, 4, 115))
    bg = Image.alpha_composite(bg, shadow.filter(ImageFilter.GaussianBlur(24)))
    bg.alpha_composite(sprite, (x, y))
    return atmosphere(bg.convert("RGB"), t, seed=round(t * 1000) + 88)


def dazed_close(t: float) -> Image.Image:
    """Cut to the face on the sofa: the impact is sold by the change of scale."""
    full = couch_frame(t)
    crop = full.crop((0, 360, 760, 1720)).resize(OUT_SIZE, Image.Resampling.LANCZOS)
    return atmosphere(crop, t, seed=round(t * 1000) + 77)


# ---------------------------------------------------------------------------
# edit decisions

def frame_at(t: float) -> Image.Image:
    t = max(0.0, min(DURATION - 0.001, t))
    if t < 6.45:
        return real_frame(t)
    if t < 7.55:
        return portal_frame(t)
    if t < 8.25:
        return couch_frame(t)
    if t < 9.35:
        return dazed_close(t)
    if t < 10.05:
        return couch_frame(t)
    if t < 14.05:
        return standing_frame(t, close=False)
    if t < 17.15:
        return standing_frame(t, close=True)
    if t < 19.4:
        return standing_frame(t, close=False)
    if t < 21.35:
        return wave_frame(t)
    return end_card(t)


def end_card(t: float) -> Image.Image:
    p = _smooth((t - 21.35) / 0.55)
    bg = room_base().filter(ImageFilter.GaussianBlur(18))
    bg = ImageEnhance.Brightness(bg).enhance(0.26)
    out = bg.convert("RGBA")
    d = ImageDraw.Draw(out, "RGBA")
    d.rectangle((0, 0, 1080, 1920), fill=(7, 5, 12, int(120 * p)))
    title = "WILDWECHSEL FM"
    sub = "DURCH DIE MATTSCHEIBE"
    small = "RADIO FÜR DRAUSSEN"
    tf = ImageFont.truetype(str(FONT_BOLD), 84)
    sf = ImageFont.truetype(str(FONT_BOLD), 31)
    lf = ImageFont.truetype(str(FONT), 25)
    for text, font, y, col in ((title, tf, 760, (244, 236, 217)),
                               (sub, sf, 875, (242, 201, 76)),
                               (small, lf, 950, (205, 185, 160))):
        box = d.textbbox((0, 0), text, font=font)
        x = (1080 - (box[2] - box[0])) // 2
        d.text((x + 4, y + 5), text, font=font, fill=(0, 0, 0, int(150 * p)))
        d.text((x, y), text, font=font, fill=(*col, int(255 * p)))
    d.rectangle((0, 1720, 1080, 1920), fill=(8, 6, 13, int(160 * p)))
    d.text((46, 1805), "WILDWECHSEL FM  ·  LOKAL PRODUZIERT", font=lf,
           fill=(220, 205, 180, int(200 * p)))
    return atmosphere(out.convert("RGB"), t, seed=round(t * 1000) + 55)


# ---------------------------------------------------------------------------
# audio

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
    # warm opening pad; drops out for the silent "what was that?" beat
    gate = _env(n, rate, 0.0, 0.8, 1.8, 0.5) * (1.0 - _env(n, rate, 2.9, 0.6, 0.0, 0.1).clip(0, 1))
    for f, a in ((110.0, 0.020), (164.81, 0.014), (220.0, 0.010), (329.63, 0.006)):
        out += a * gate * np.sin(2 * math.pi * f * t)
    # tension: low pulse and a high sine that rises with the force
    tension = _env(n, rate, 3.9, 0.8, 2.0, 0.5)
    pulse = (np.sin(2 * math.pi * 2.0 * t) > 0.82).astype(np.float32)
    out += 0.022 * tension * pulse * np.sin(2 * math.pi * 55 * t)
    rise = _env(n, rate, 4.6, 0.4, 1.5, 0.2)
    out += 0.010 * rise * np.sin(2 * math.pi * (220 + 300 * np.clip((t - 4.6) / 2.2, 0, 1)) * t)
    # impact hit
    hit = _env(n, rate, 7.55, 0.006, 0.03, 1.2)
    out += 0.18 * hit * np.sin(2 * math.pi * 48 * t) * np.exp(-np.maximum(0, t - 7.55) * 3.4)
    # playful little bass figure after he stands up
    play = _env(n, rate, 10.2, 0.3, 7.0, 0.8)
    bass = np.zeros(n, dtype=np.float32)
    for i, f in enumerate((55.0, 65.41, 73.42, 55.0, 55.0, 65.41, 82.41, 73.42)):
        st = 10.5 + i * 1.15
        local = ((t >= st) & (t < st + 0.42)).astype(np.float32)
        bass += local * np.sin(2 * math.pi * f * t)
    out += 0.020 * play * bass
    # light chord under the spoken button; ducked in the mix
    voice_bed = _env(n, rate, 13.6, 0.6, 4.0, 0.8)
    for f, a in ((130.81, 0.010), (196.0, 0.007), (261.63, 0.005)):
        out += a * voice_bed * np.sin(2 * math.pi * f * t + 0.2)
    # final resolve
    end = _env(n, rate, 20.0, 0.8, 1.8, 1.2)
    for f, a in ((110.0, 0.015), (164.81, 0.010), (220.0, 0.007), (277.18, 0.005)):
        out += a * end * np.sin(2 * math.pi * f * t)
    return out.astype(np.float32)


def _sfx(rate: int, duration: float) -> np.ndarray:
    n = round(rate * duration)
    t = np.arange(n) / rate
    rng = np.random.default_rng(20261207)
    out = np.zeros(n, dtype=np.float32)
    # room tone
    out += 0.006 * np.sin(2 * math.pi * 60 * t) + 0.003 * np.sin(2 * math.pi * 120 * t)
    out += 0.0035 * rng.normal(0, 1, n).astype(np.float32)
    # TV static, grows during the notice and the pull
    static_env = _env(n, rate, 1.8, 0.7, 2.6, 0.8)
    noise = rng.normal(0, 1, n).astype(np.float32)
    noise = np.diff(noise, prepend=noise[0])
    out += 0.050 * static_env * noise
    # low suction whine
    suck_env = _env(n, rate, 4.0, 0.7, 1.7, 0.5)
    out += 0.065 * suck_env * np.sin(2 * math.pi * (62 + 110 * np.clip((t - 4.0) / 2.4, 0, 1)) * t)
    # air whoosh into the screen
    w_env = _env(n, rate, 6.35, 0.08, 0.15, 0.42)
    whoosh = rng.normal(0, 1, n).astype(np.float32)
    whoosh = np.diff(whoosh, prepend=whoosh[0])
    out += 0.16 * w_env * whoosh
    # crash: thump, wood/cushion creak, debris
    hit = _env(n, rate, 7.55, 0.004, 0.03, 0.85)
    out += 0.44 * hit * np.sin(2 * math.pi * 46 * t) * np.exp(-np.maximum(0, t - 7.55) * 5.0)
    out += 0.18 * hit * rng.normal(0, 1, n).astype(np.float32)
    creak = _env(n, rate, 7.62, 0.02, 0.25, 0.55)
    out += 0.045 * creak * np.sin(2 * math.pi * (170 + 30 * np.sin(2 * math.pi * 2.0 * t)) * t)
    # dizzy stars / cartoon twinkle
    tw = _env(n, rate, 8.2, 0.2, 1.2, 0.4)
    out += 0.025 * tw * np.sin(2 * math.pi * (1200 + 140 * np.sin(2 * math.pi * 3.0 * t)) * t)
    # spring up
    spring = _env(n, rate, 10.02, 0.03, 0.10, 0.30)
    out += 0.055 * spring * np.sin(2 * math.pi * (140 + 420 * np.clip((t - 10.02) / 0.25, 0, 1)) * t)
    # zipper / cloth adjustment
    zip_env = _env(n, rate, 12.25, 0.02, 0.45, 0.2)
    out += 0.030 * zip_env * np.diff(rng.normal(0, 1, n).astype(np.float32), prepend=0)
    # door-like low button at the end
    end_hit = _env(n, rate, 22.4, 0.004, 0.03, 0.55)
    out += 0.08 * end_hit * np.sin(2 * math.pi * 90 * t) * np.exp(-np.maximum(0, t - 22.4) * 8)
    return out.astype(np.float32)


def build_voice(force: bool = False) -> dict:
    voice_dir = PROJECT / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    meta = voice_dir / "lipsync.json"
    raw = voice_dir / "voice.wav"
    if meta.is_file() and raw.is_file() and not force:
        return json.loads(meta.read_text(encoding="utf-8"))
    from tools.lipsync_de import build_timeline
    data = build_timeline([LINE], voice_dir, model=VOICE_MODEL, intro=VOICE_START, total=DURATION)
    return data


def build_audio(force: bool = False) -> Path:
    mix_path = PROJECT / "mix.wav"
    if mix_path.is_file() and not force:
        return mix_path
    build_voice(force=force)
    voice_dir = PROJECT / "voice"
    raw = voice_dir / "voice.wav"
    fx = voice_dir / "voice-fx.wav"
    af = ("highpass=f=75,lowpass=f=9000,equalizer=f=2450:t=q:w=1.4:g=1.4,"
          "acompressor=threshold=-21dB:ratio=4:attack=5:release=150,"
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
    speech = (t >= VOICE_START - 0.05) & (t <= VOICE_START + 2.9)
    duck = np.ones(n, dtype=np.float32)
    duck[speech] = 0.42
    mix = voice * 1.0 + bed * duck + sfx
    left = mix + 0.08 * bed
    right = mix - 0.08 * bed
    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo *= min(1.0, 0.92 / peak)
    _write_wav(mix_path, stereo, rate)
    return mix_path


# ---------------------------------------------------------------------------
# render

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


def export_profiles(master: Path = OUTPUT) -> tuple[Path, Path]:
    jobs = ((TIKTOK, "6M", "8M", "12M", "128k"),
            (YOUTUBE, "12M", "16M", "24M", "192k"))
    for target, bitrate, maxrate, bufsize, audio in jobs:
        cmd = [_ffmpeg(), "-y", "-nostdin", "-i", str(master),
               "-c:v", "libx264", "-preset", "medium", "-b:v", bitrate,
               "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
               "-profile:v", "high", "-level", "4.2", "-c:a", "aac", "-b:a", audio,
               "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(target)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return TIKTOK, YOUTUBE


def contact_sheet(path: Path | None = None, times: list[float] | None = None) -> Path:
    path = path or (ROOT / "output" / "wildwechsel-ralle-durch-die-mattscheibe-contact.jpg")
    times = times or [0.6, 2.2, 4.6, 5.9, 6.8, 7.3, 7.8, 8.6, 9.6, 10.8,
                      12.6, 14.8, 16.2, 18.6, 21.2, 23.2]
    thumbs = []
    for when in times:
        im = frame_at(when).resize((270, 480), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 80, 28), fill=(0, 0, 0))
        d.text((6, 5), f"{when:.1f}", font=ImageFont.truetype(str(FONT), 18), fill=(255, 220, 80))
        thumbs.append(im)
    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (270 * cols, 480 * rows), (12, 9, 14))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=93)
    return path


def _main(argv: list[str]) -> int:
    if "--still" in argv:
        t = float(argv[argv.index("--still") + 1])
        path = PROJECT / "stills" / f"still-{t:05.2f}.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame_at(t).save(path, quality=94)
        print(path)
        return 0
    if "--contact" in argv:
        print(contact_sheet())
        return 0
    force = "--force" in argv
    preview = "--preview" in argv
    out = render(force=force, preview=preview)
    print(out)
    if not preview:
        contact_sheet()
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
