"""Build reusable 9:16 brand bumpers from approved Ralle artwork only.

The old vector intro is intentionally not used. This tool takes the approved
couch background, adds typography and a gentle push-in, and writes local MP4s.
No character is redrawn.
"""
from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "ralle" / "backgrounds" / "couch-scene.jpg"
FONT_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_REG = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
OUT_DIR = ROOT / "assets" / "intro"
W, H, FPS = 1080, 1920, 24


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REG), size)


def _plate() -> Image.Image:
    image = Image.open(SOURCE).convert("RGB")
    image = ImageOps.fit(image, (W, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.42))
    image = ImageEnhance.Brightness(image).enhance(0.42)
    image = ImageEnhance.Contrast(image).enhance(0.92)
    image = image.filter(ImageFilter.GaussianBlur(1.2))
    return image


def _frame(base: Image.Image, kind: str, t: float, duration: float) -> Image.Image:
    zoom = 1.0 + 0.035 * (t / duration)
    if zoom != 1.0:
        big = base.resize((round(W * zoom), round(H * zoom)), Image.Resampling.LANCZOS)
        left = (big.width - W) // 2
        top = (big.height - H) // 2
        frame = big.crop((left, top, left + W, top + H))
    else:
        frame = base.copy()
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Subtle vignette and a warm radio halo.
    draw.ellipse((-300, 300, W + 300, H - 200), fill=(70, 22, 10, 35))
    draw.rectangle((0, 0, W, H), fill=(8, 5, 12, 92))
    if kind == "intro":
        title = "WILDWECHSEL FM"
        subtitle = "RADIO FUER DRAUSSEN"
        small = "EINE RALLE-PRODUKTION"
    else:
        title = "BIS ZUR"
        subtitle = "NAECHSTEN FOLGE"
        small = "WILDWECHSEL FM"
    # Fade in/out, but keep the text readable in the middle.
    alpha = min(1.0, t / 0.35, (duration - t) / 0.45)
    alpha = max(0.0, alpha)
    title_font = _font(92 if kind == "intro" else 100, bold=True)
    sub_font = _font(48 if kind == "intro" else 62, bold=True)
    small_font = _font(25)
    def center_text(text: str, font: ImageFont.FreeTypeFont, y: int, fill: tuple) -> None:
        box = draw.textbbox((0, 0), text, font=font)
        x = (W - (box[2] - box[0])) // 2
        draw.text((x + 4, y + 5), text, font=font, fill=(0, 0, 0, int(180 * alpha)))
        draw.text((x, y), text, font=font, fill=(*fill, int(255 * alpha)))
    center_text(title, title_font, 300, (244, 236, 217))
    center_text(subtitle, sub_font, 420, (242, 201, 76))
    center_text(small, small_font, 500, (210, 190, 160))
    # Bottom station strip, not a character.
    draw.rectangle((0, H - 210, W, H), fill=(10, 7, 15, int(190 * alpha)))
    center_text("WILDWECHSEL FM  ·  LOKAL PRODUZIERT", small_font, H - 145, (235, 220, 195))
    # Scanlines and grain.
    rng = np.random.default_rng(20261206)
    arr = np.asarray(frame).astype(np.int16)
    grain = rng.normal(0, 5.0, (H, W, 1)).astype(np.int16)
    arr = np.clip(arr + grain, 0, 255).astype(np.uint8)
    frame = Image.fromarray(arr).convert("RGBA")
    frame = Image.alpha_composite(frame, overlay)
    scan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scan)
    for y in range(0, H, 4):
        sd.line((0, y, W, y), fill=(0, 0, 0, 18))
    return Image.alpha_composite(frame, scan).convert("RGB")


def _audio(path: Path, duration: float, kind: str) -> None:
    rate = 48000
    n = int(round(duration * rate))
    t = np.arange(n) / rate
    rng = np.random.default_rng(20261206 if kind == "intro" else 20261207)
    pad = 0.012 * np.sin(2 * math.pi * 110 * t) + 0.008 * np.sin(2 * math.pi * 165 * t)
    pad += 0.005 * np.sin(2 * math.pi * 220 * t)
    fade = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (duration - t) / 0.45)
    if kind == "intro":
        noise = rng.normal(0, 0.012, n) * np.clip((0.8 - t) / 0.8, 0, 1)
        click = np.exp(-((t - 1.55) ** 2) / 0.0004) * 0.05
    else:
        noise = np.zeros(n)
        click = np.exp(-((t - 1.2) ** 2) / 0.0006) * 0.035
    mono = (pad + noise + click) * fade
    stereo = np.stack([mono, np.roll(mono, 180)], axis=1)
    stereo *= min(1.0, 0.7 / max(0.001, np.max(np.abs(stereo))))
    pcm = (stereo * 32767).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())


def build(kind: str, output: Path) -> Path:
    duration = 2.6 if kind == "intro" else 2.7
    total = int(round(duration * FPS))
    base = _plate()
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        for i in range(total):
            _frame(base, kind, i / FPS, duration).save(tmpdir / f"frame_{i:05d}.png")
        audio = tmpdir / "audio.wav"
        _audio(audio, duration, kind)
        output.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tmpdir / "frame_%05d.png"),
            "-i", str(audio), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
            "-crf", "22", "-maxrate", "12M", "-bufsize", "20M", "-c:a", "aac",
            "-b:a", "160k", "-ar", "48000", "-ac", "2", "-t", f"{duration:.3f}",
            "-movflags", "+faststart", str(output),
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr[-2000:])
    return output


if __name__ == "__main__":
    print(build("intro", OUT_DIR / "intro-9x16-v8-safe.mp4"))
    print(build("outro", OUT_DIR / "outro-9x16-v8-safe.mp4"))
