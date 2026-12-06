"""15-second TV-transition technical film built on the 2D Ralle rig."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .config import ASSETS, FPS, ROOT
from .rig2d import RigPose, load_rig
from .warp import cover

OUT_SIZE = (1080, 1920)
DURATION = 15.0
PROJECT = ROOT / "productions" / "ralle-tv-transition-rig"
OUTPUT = ROOT / "output" / "wildwechsel-ralle-tv-transition-15s.mp4"
BRANDED = OUTPUT.with_name("wildwechsel-ralle-tv-transition-15s-branded.mp4")
INTRO = ROOT / "assets" / "intro" / "intro-9x16-v8-safe.mp4"
OUTRO = ROOT / "assets" / "intro" / "outro-9x16-v8-safe.mp4"
VOICE_DIR = PROJECT / "voice"
STUDIO = ASSETS / "backgrounds" / "neutral-paper.png"
ROOM = ASSETS / "backgrounds" / "living-room.jpg"
FONT_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
PORTAL = (540, 1010)


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT), size)


def _smooth(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _camera(image: Image.Image, zoom: float, cx: float = .5, cy: float = .5) -> Image.Image:
    if zoom <= 1.001:
        return image
    w, h = image.size
    cw, ch = round(w / zoom), round(h / zoom)
    left = max(0, min(w - cw, round(w * cx - cw / 2)))
    top = max(0, min(h - ch, round(h * cy - ch / 2)))
    return image.crop((left, top, left + cw, top + ch)).resize((w, h), Image.Resampling.LANCZOS)


def _vignette(image: Image.Image, strength: float = .55) -> Image.Image:
    w, h = image.size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    mask = np.clip((d - .45) / .9, 0, 1) ** 1.6 * strength
    arr = np.asarray(image).astype(np.float32)
    arr *= (1.0 - mask[..., None])
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


@lru_cache(maxsize=1)
def _studio_bg() -> Image.Image:
    base = cover(Image.open(STUDIO).convert("RGB"), OUT_SIZE, (.5, .5))
    d = ImageDraw.Draw(base, "RGBA")
    d.rounded_rectangle((54, 170, 1026, 1510), radius=72, fill=(42, 31, 34, 255),
                        outline=(20, 14, 16, 255), width=10)
    d.rounded_rectangle((88, 204, 992, 1476), radius=52, fill=(241, 228, 196, 255))
    for y in range(220, 1470, 5):
        d.line((100, y, 980, y), fill=(120, 92, 74, 14), width=1)
    d.rounded_rectangle((150, 260, 930, 420), radius=18, fill=(196, 38, 78, 255))
    d.text((540, 340), "WILDWECHSEL FM", font=_font(62, True), fill=(250, 238, 210, 255), anchor="mm")
    d.text((540, 430), "DURCH DIE MATTSCHEIBE", font=_font(27, True), fill=(52, 34, 36, 255), anchor="mm")
    return _vignette(base, .35)


@lru_cache(maxsize=1)
def _room_bg() -> Image.Image:
    base = cover(Image.open(ROOM).convert("RGB"), OUT_SIZE, (.5, .5))
    return _vignette(ImageEnhance.Brightness(base).enhance(.86), .5)


@lru_cache(maxsize=1)
def _timeline() -> dict:
    return json.loads((VOICE_DIR / "lipsync.json").read_text(encoding="utf-8"))


def _viseme_at(t: float) -> str:
    for seg in _timeline().get("visemes", []):
        if seg["start"] <= t < seg["end"]:
            return str(seg["viseme"]).lower()
    return "rest"


def _blink_at(t: float) -> float:
    for center in (2.2, 4.4, 8.9, 12.1):
        d = abs(t - center)
        if d < .09:
            return 1.0 - d / .09
    return 0.0


def _rig_at(t: float) -> tuple[Image.Image, int, int, float]:
    rig = load_rig()

    def _render(pose: RigPose) -> Image.Image:
        pose.blink = _blink_at(t)
        return rig.render(pose)
    phase = t * 2 * math.pi * 1.9
    if t < 1.55:
        u = _smooth((t - .15) / 1.4)
        pose = rig.walk_pose(phase, .9)
        return _render(pose), round(_lerp(-260, 540, u)), 1760, 1.08
    if t < 4.9:
        gesture = .45 + .35 * math.sin(t * 2.4)
        pose = rig.talking_pose(t * 3.0, _viseme_at(t), gesture)
        return _render(pose), 540, 1760, 1.08
    if t < 5.35:
        pose = RigPose(head="surprised", arm_left=-18, arm_right=18, tail=12,
                       body_angle=-2, body_y=-3)
        return _render(pose), 540, 1760, 1.08
    if t < 6.25:
        u = _smooth((t - 5.35) / .90)
        pose = RigPose(head="surprised", arm_left=-30 - 8 * u, arm_right=30 + 8 * u,
                       leg_left=8 * u, leg_right=-8 * u, tail=16 * u,
                       head_angle=8 * u, squash=1.0 - .20 * u)
        layer = _render(pose)
        layer = layer.resize((max(1, round(layer.width * (1 - .55 * u))),
                              max(1, round(layer.height * (1 - .55 * u)))), Image.Resampling.LANCZOS)
        return layer, round(_lerp(540, PORTAL[0], u)), round(_lerp(1740, PORTAL[1] + 380, u)), 1.0
    if t < 6.75:
        return Image.new("RGBA", (1, 1)), 540, 1740, 1.0
    if t < 7.65:
        u = (t - 6.75) / .90
        fall = 1.0 - (1.0 - _smooth(u)) ** 2
        pose = RigPose(head="sad", arm_left=-18, arm_right=18, leg_left=8, leg_right=-8,
                       tail=12, body_angle=5 * (1 - u), squash=1.0 + .05 * (1 - u),
                       mouth=_viseme_at(t))
        return _render(pose), 540, round(_lerp(-520, 1800, fall)), 1.22
    if t < 8.6:
        pose = RigPose(head="sad", arm_left=-22, arm_right=24, leg_left=10, leg_right=-10,
                       tail=8, squash=.86, body_angle=4, mouth=_viseme_at(t))
        return _render(pose), 540, 1835, 1.22
    if t < 11.9:
        u = _smooth((t - 8.6) / 1.2)
        pose = RigPose(head="smug", arm_left=-12 + 18 * u, arm_right=10 - 14 * u,
                       leg_left=4 * u, leg_right=-4 * u, tail=8 * math.sin(t * 2),
                       squash=.86 + .14 * u, body_angle=4 * (1 - u), mouth=_viseme_at(t))
        return _render(pose), 540, 1835, 1.22
    gesture = .5 + .4 * math.sin((t - 11.9) * 4.0)
    pose = rig.talking_pose(t * 3.4, _viseme_at(t), gesture)
    pose.head = "smug"
    pose.head_angle += 2.5 * math.sin(t * 2.2)
    return _render(pose), 540, 1835, 1.22


def _static(t: float, label: bool = True) -> Image.Image:
    rng = np.random.default_rng(round(t * 1000))
    noise = rng.normal(0, 1, (OUT_SIZE[1], OUT_SIZE[0], 1)).repeat(3, axis=2)
    img = Image.fromarray(np.clip(128 + noise * 70, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(12):
        y = rng.integers(0, OUT_SIZE[1])
        d.line((0, int(y), OUT_SIZE[0], int(y)), fill=(255, 255, 255, 30), width=int(rng.integers(1, 4)))
    if label:
        d.rounded_rectangle((90, 820, 990, 1100), radius=24, fill=(22, 15, 18, 214),
                            outline=(196, 38, 78, 255), width=7)
        d.text((540, 910), "SIGNAL ...", font=_font(58, True), fill=(250, 236, 208, 255), anchor="mm")
        d.text((540, 1010), "KANAL 02", font=_font(30, True), fill=(236, 92, 126, 255), anchor="mm")
    return img


def _portal(t: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    if 5.0 <= t < 6.75:
        u = (t - 5.0) / 1.75
        cx, cy = PORTAL
        d = ImageDraw.Draw(layer, "RGBA")
        for i in range(7):
            r = int(120 + 330 * u + i * 42 + 8 * math.sin(t * 12 + i))
            d.ellipse((cx - r, cy - r * 1.25, cx + r, cy + r * 1.25),
                      outline=(255, 210, 90, max(0, 150 - i * 18)), width=max(2, 8 - i))
        glow = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((cx - 240, cy - 300, cx + 240, cy + 300), fill=(255, 214, 92, 90))
        layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(48)))
    return layer


def _dust(t: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    if 7.25 <= t < 8.3:
        u = (t - 7.25) / 1.05
        d = ImageDraw.Draw(layer)
        rng = np.random.default_rng(7)
        for _ in range(22):
            ang = rng.uniform(0, 2 * math.pi)
            dist = 40 + 190 * u * rng.uniform(.5, 1.2)
            x = 540 + math.cos(ang) * dist
            y = 1810 + math.sin(ang) * dist * .35
            r = max(2, round(18 * (1 - u) * rng.uniform(.5, 1.0)))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(232, 212, 178, int(170 * (1 - u))))
    return layer


def _title(t: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    if t < 1.5:
        a = int(255 * min(1.0, (1.5 - t) / .35))
        d.rectangle((0, 780, OUT_SIZE[0], 1140), fill=(28, 18, 22, int(a * .86)))
        d.text((540, 890), "WILDWECHSEL FM", font=_font(92, True), fill=(250, 236, 208, a), anchor="mm")
        d.text((540, 1000), "FOLGE 02 · DURCH DIE MATTSCHEIBE", font=_font(30, True),
               fill=(236, 92, 126, a), anchor="mm")
        d.text((540, 1075), "Technischer Test · 15 Sekunden", font=_font(27),
               fill=(238, 226, 204, int(a * .8)), anchor="mm")
    if t >= 14.05:
        u = min(1.0, (t - 14.05) / .40)
        a = int(255 * u)
        d.rectangle((0, 0, OUT_SIZE[0], OUT_SIZE[1]), fill=(22, 15, 18, a))
        d.rounded_rectangle((84, 660, 996, 1260), radius=42,
                            fill=(241, 228, 196, a), outline=(196, 38, 78, a), width=9)
        d.rounded_rectangle((120, 700, 960, 780), radius=12, fill=(196, 38, 78, a))
        d.text((540, 740), "WILDWECHSEL FM", font=_font(44, True), fill=(250, 238, 210, a), anchor="mm")
        d.text((540, 900), "Bis zur", font=_font(54), fill=(52, 34, 36, a), anchor="mm")
        d.text((540, 975), "nächsten Folge!", font=_font(62, True), fill=(52, 34, 36, a), anchor="mm")
        d.text((540, 1080), "Ralle kommt zurück.", font=_font(34), fill=(120, 48, 64, a), anchor="mm")
        d.text((540, 1200), "Wildwechsel FM · lokale Produktion", font=_font(23),
               fill=(90, 70, 62, a), anchor="mm")
    return layer


def frame_at(t: float) -> Image.Image:
    rig, cx, feet, scale = _rig_at(t)
    if 6.25 <= t < 6.75:
        img = _static(t)
        if t < 6.45:
            img = Image.blend(img, Image.new("RGB", OUT_SIZE, (255, 245, 218)), min(.55, (t - 6.25) / .20))
        return img
    if t < 5.0:
        bg = _camera(_studio_bg(), _lerp(1.0, 1.06, min(1.0, t / 5.0)))
    elif t < 6.25:
        bg = _studio_bg()
    elif t < 7.25:
        bg = _room_bg().filter(ImageFilter.GaussianBlur(3))
    else:
        bg = _camera(_room_bg(), _lerp(1.10, 1.0, min(1.0, (t - 7.25) / 7.75)))
    if 6.75 <= t < 7.25:
        bg = _room_bg().filter(ImageFilter.GaussianBlur(max(0.0, 4.0 * (1 - (t - 6.75) / .5))))
    if t >= 7.25:
        bg = _room_bg()

    img = bg.copy()
    if rig.width > 2:
        target_h = round(1040 * scale)
        layer = rig
        box = layer.getbbox()
        if box:
            layer = layer.crop(box)
        w = max(1, round(layer.width * target_h / layer.height))
        layer = layer.resize((w, target_h), Image.Resampling.LANCZOS)
        img.paste(layer, (cx - w // 2, feet - target_h), layer)
    if 5.0 <= t < 6.25:
        img = Image.blend(img, Image.new("RGB", OUT_SIZE, (255, 218, 120)), .10 + .20 * ((t - 5.0) / 1.25))
    if t >= 7.25:
        dust = _dust(t)
        img.paste(dust, (0, 0), dust)
    portal = _portal(t)
    img.paste(portal, (0, 0), portal)
    if 7.25 <= t < 7.75:
        img.paste(_static(t, label=False), (0, 0), Image.new("L", OUT_SIZE, int(90 * (1 - (t - 7.25) / .5))))
    title = _title(t)
    img.paste(title, (0, 0), title)
    grain = np.random.default_rng(round(t * 100)).normal(0, 2.4, (OUT_SIZE[1], OUT_SIZE[0], 1))
    arr = np.asarray(img).astype(np.float32) + grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate()
        channels = w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, rate


def _resample(data: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst:
        return data
    n = round(len(data) * dst / src)
    return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data).astype(np.float32)


def _env(n: int, rate: int, start: float, attack: float, hold: float, release: float) -> np.ndarray:
    t = np.arange(n) / rate
    env = np.zeros(n, dtype=np.float32)
    a0, a1, h1, r1 = start, start + attack, start + attack + hold, start + attack + hold + release
    env[(t >= a0) & (t < a1)] = (t[(t >= a0) & (t < a1)] - a0) / max(1e-4, attack)
    env[(t >= a1) & (t < h1)] = 1.0
    env[(t >= h1) & (t < r1)] = 1.0 - (t[(t >= h1) & (t < r1)] - h1) / max(1e-4, release)
    return env


def _bed(rate: int) -> np.ndarray:
    n = round(rate * DURATION)
    t = np.arange(n) / rate
    chords = [(110.0, 164.81, 220.0), (87.31, 130.81, 174.61),
              (130.81, 196.0, 261.63), (98.0, 146.83, 196.0)]
    out = np.zeros(n, dtype=np.float32)
    bar = DURATION / len(chords)
    for i, chord in enumerate(chords):
        local = np.clip((t - i * bar) / bar, 0, 1)
        env = np.sin(np.pi * local) ** .7
        for f in chord:
            out += .010 * env * np.sin(2 * math.pi * f * t + .4 * i)
    return out.astype(np.float32)


def _sfx(rate: int) -> np.ndarray:
    n = round(rate * DURATION)
    t = np.arange(n) / rate
    rng = np.random.default_rng(20261203)
    out = np.zeros(n, dtype=np.float32)
    for at in (0.35, 0.72, 1.09, 1.46):
        env = _env(n, rate, at, .01, .03, .08)
        out += .06 * env * np.sin(2 * math.pi * 78 * t)
    env = _env(n, rate, 5.0, .7, .35, .25)
    out += .08 * env * np.diff(rng.normal(0, 1, n).astype(np.float32), prepend=0)
    env = _env(n, rate, 6.2, .02, .35, .15)
    out += .12 * env * rng.normal(0, 1, n).astype(np.float32)
    env = _env(n, rate, 7.22, .005, .03, .55)
    out += .40 * env * np.sin(2 * math.pi * 52 * t) * np.exp(-np.maximum(0, t - 7.22) * 5)
    out += .18 * env * rng.normal(0, 1, n).astype(np.float32)
    return out.astype(np.float32)


def build_audio(force: bool = False) -> Path:
    PROJECT.mkdir(parents=True, exist_ok=True)
    mix_path = PROJECT / "mix.wav"
    if mix_path.is_file() and not force:
        return mix_path
    voice, vrate = _read_wav(VOICE_DIR / "voice.wav")
    rate = 48000
    n = round(DURATION * rate)
    voice = _resample(voice, vrate, rate)
    if len(voice) < n:
        voice = np.pad(voice, (0, n - len(voice)))
    voice = voice[:n]
    t = np.arange(n) / rate
    bed = _bed(rate)
    sfx = _sfx(rate)
    speech = np.zeros(n, dtype=bool)
    for line in _timeline().get("lines", []):
        speech |= (t >= line["start"] - .08) & (t <= line["end"] + .08)
    duck = np.where(speech, .42, 1.0).astype(np.float32)
    mix = voice * .98 + bed * duck + sfx
    stereo = np.stack([mix + .08 * bed, mix - .08 * bed], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo *= min(1.0, .92 / peak)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(str(mix_path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())
    return mix_path


def render(force: bool = False) -> Path:
    frames = PROJECT / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    total = round(DURATION * FPS)
    if force or not (frames / f"frame_{total - 1:05d}.png").is_file():
        for i in range(total):
            frame_at(i / FPS).save(frames / f"frame_{i:05d}.png", compress_level=1)
    build_audio(force=force)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [_ffmpeg(), "-y", "-nostdin", "-framerate", str(FPS), "-i", str(frames / "frame_%05d.png"),
           "-i", str(PROJECT / "mix.wav"), "-c:v", "libx264", "-preset", "medium",
           "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", str(OUTPUT)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (PROJECT / "production.json").write_text(json.dumps({
        "title": "Durch die Mattscheibe – 15s Rig-Test",
        "duration": DURATION, "fps": FPS, "size": OUT_SIZE,
        "source": "assets/ralle/rig2d + approved sheets",
        "output": str(OUTPUT.relative_to(ROOT)),
        "voice": "Piper de_DE thorsten (local)",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    publish()
    return OUTPUT


def branded(master: Path | None = None) -> Path:
    """Wrap the 15s test with the reusable series intro and outro."""
    master = master or OUTPUT
    if not INTRO.is_file() or not OUTRO.is_file():
        raise FileNotFoundError("intro/outro assets missing")
    cmd = [_ffmpeg(), "-y", "-nostdin", "-loglevel", "error",
           "-i", str(INTRO), "-i", str(master), "-i", str(OUTRO),
           "-filter_complex",
           "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", str(BRANDED)]
    subprocess.run(cmd, check=True)
    publish()
    return BRANDED


def publish() -> Path:
    """Keep the mobile gallery in sync with the rendered master."""
    PROJECT.mkdir(parents=True, exist_ok=True)
    if OUTPUT.is_file():
        shutil.copy2(OUTPUT, PROJECT / "final.mp4")
        frame_at(2.0).save(PROJECT / "thumbnail.jpg", quality=92)
        contact = make_contact()
        if contact.is_file():
            shutil.copy2(contact, PROJECT / "contact.jpg")
    for name in ("tiktok", "youtube"):
        src = OUTPUT.parent / f"wildwechsel-ralle-tv-transition-15s-{name}.mp4"
        if src.is_file():
            shutil.copy2(src, PROJECT / f"final-{name}.mp4")
    if BRANDED.is_file():
        shutil.copy2(BRANDED, PROJECT / "final-branded.mp4")
    meta = {
        "id": PROJECT.name,
        "title": "Durch die Mattscheibe – 15s Rig-Test",
        "duration": DURATION,
        "size": list(OUT_SIZE),
        "fps": FPS,
        "format": "9:16",
        "notes": "2D-Cutout-Rig aus freigegebenen Zeichnungen; lokale Piper-Stimme; kein Cloud-Dienst.",
    }
    (PROJECT / "project.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (PROJECT / "production.json").write_text(json.dumps({
        **meta,
        "source": "assets/ralle/rig2d + approved sheets",
        "output": str(OUTPUT.relative_to(ROOT)),
        "voice": "Piper de_DE thorsten (local)",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return PROJECT


def export_profiles(master: Path | None = None) -> list[Path]:
    master = master or OUTPUT
    out_dir = OUTPUT.parent
    profiles = {
        "tiktok": ["-b:v", "6M", "-maxrate", "7M", "-bufsize", "12M", "-c:a", "aac", "-b:a", "128k"],
        "youtube": ["-b:v", "12M", "-maxrate", "14M", "-bufsize", "24M", "-c:a", "aac", "-b:a", "192k"],
    }
    paths: list[Path] = []
    for name, args in profiles.items():
        target = out_dir / f"wildwechsel-ralle-tv-transition-15s-{name}.mp4"
        cmd = [_ffmpeg(), "-y", "-nostdin", "-loglevel", "error", "-i", str(master),
               "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
               *args, "-movflags", "+faststart", str(target)]
        subprocess.run(cmd, check=True)
        paths.append(target)
    publish()
    return paths


def make_contact(path: Path | None = None) -> Path:
    times = [0.5, 1.5, 2.5, 4.0, 5.5, 6.2, 6.6, 7.5, 8.5, 10.0, 12.0, 13.5, 14.5, 14.9]
    thumbs = []
    for t in times:
        im = frame_at(t)
        im.thumbnail((270, 480), Image.Resampling.LANCZOS)
        thumbs.append((t, im))
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 270, rows * 500), (238, 232, 216))
    d = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(thumbs):
        x, y = (i % cols) * 270, (i // cols) * 500
        sheet.paste(im, (x, y + 20))
        d.text((x + 5, y + 3), f"{t:.1f}s", fill=(20, 20, 20))
    path = path or OUTPUT.parent / "wildwechsel-ralle-tv-transition-15s-contact.jpg"
    sheet.save(path, quality=92)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="15s Ralle TV-transition technical test")
    parser.add_argument("--force", action="store_true", help="render all frames again")
    parser.add_argument("--profiles", action="store_true", help="export TikTok and YouTube profiles")
    parser.add_argument("--branded", action="store_true", help="add reusable intro and outro")
    parser.add_argument("--contact", action="store_true", help="build a contact sheet")
    parser.add_argument("--still", type=float, help="write one still at this second")
    args = parser.parse_args()
    if args.still is not None:
        target = PROJECT / f"still-{args.still:04.1f}.jpg"
        frame_at(args.still).save(target, quality=94)
        print(target)
        return
    if args.contact:
        print(make_contact())
        return
    if args.branded:
        print(branded())
        return
    if args.profiles:
        for path in export_profiles():
            print(path)
        return
    print(render(force=args.force))


if __name__ == "__main__":
    main()
