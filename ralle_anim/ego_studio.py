"""Alter-ego studio episode: six approved personalities, one animated rig.

The visuals of the egos are the locked panels from sheet 05. The body is the
approved 2D cutout rig; the performance changes tempo, posture, head shape,
gesture and voice colour. No new character is drawn and nothing is published.
"""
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
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import FPS, ROOT
from .egos import EGOS, Ego
from .rig2d import RigPose, load_rig
from .tv_transition import _camera, _font, _room_bg
from .warp import cover

OUT_SIZE = (1080, 1920)
PROJECT = ROOT / "productions" / "ralle-alter-ego-studio"
OUTPUT = ROOT / "output" / "wildwechsel-ralle-alter-ego-studio.mp4"
VOICE_DIR = PROJECT / "voice"
MODEL = ROOT / "models" / "voice.onnx"
TITLE = "ALTER-EGO-STUDIO"
INTRO_SECONDS = 1.4
END_SECONDS = 1.8

LINES = [
    "Ich bin Ralle. Und ich kann jeder sein.",
    "Bitte die Mattscheibe polieren!",
    "Dat Ding hat wieder Kontaktprobleme.",
    "Der Chipdieb war der Fernseher. Fall gelöst.",
    "Und jetzt: Glitzer, Baby!",
    "Wildwechsel FM. Bleibt dran.",
]
EGO_ORDER = ["klassisch", "forscher", "mechaniker", "detektiv", "disco", "klassisch"]
SHOTS = {
    "klassisch": (1.10, 1780, 1.04, .65),
    "forscher": (1.18, 1840, 1.08, .42),
    "mechaniker": (1.08, 1760, 1.06, .55),
    "detektiv": (1.58, 2280, 1.10, .30),
    "disco": (1.02, 1740, 1.06, .85),
    "stunt": (1.15, 1800, 1.10, .95),
}


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


@lru_cache(maxsize=1)
def _timeline() -> dict:
    path = VOICE_DIR / "lipsync.json"
    if not path.is_file():
        build_voice()
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def duration() -> float:
    return round(float(_timeline()["duration"]) + END_SECONDS, 3)


def _viseme_at(t: float) -> str:
    for seg in _timeline().get("visemes", []):
        if seg["start"] <= t < seg["end"]:
            return str(seg["viseme"]).lower()
    return "rest"


def _line_index(t: float) -> int:
    lines = _timeline().get("lines", [])
    for i, line in enumerate(lines):
        if line["start"] <= t < line["end"] + .25:
            return i
    for i in range(len(lines) - 1, -1, -1):
        if t >= lines[i]["end"]:
            return i
    return 0


def _blink_at(t: float) -> float:
    for center in (2.1, 4.5, 7.9, 11.2, 14.4, 17.2):
        d = abs(t - center)
        if d < .09:
            return 1.0 - d / .09
    return 0.0


def _portrait(ego: Ego) -> Image.Image:
    if not ego.portrait.is_file():
        return Image.new("RGBA", (1, 1))
    panel = Image.open(ego.portrait).convert("RGB")
    return cover(panel, (520, 1100), (.5, .30)).convert("RGBA")


def _paper_card(width: int, height: int, accent: tuple[int, int, int]) -> Image.Image:
    card = Image.new("RGBA", (width, height), (241, 228, 196, 255))
    d = ImageDraw.Draw(card, "RGBA")
    d.rounded_rectangle((0, 0, width - 1, height - 1), radius=30,
                        outline=(42, 31, 34, 255), width=8)
    d.rectangle((18, 18, width - 18, 88), fill=(*accent, 255))
    for y in range(100, height - 20, 7):
        d.line((24, y, width - 24, y), fill=(120, 92, 74, 14), width=1)
    return card


def _intro(t: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    if t >= INTRO_SECONDS:
        return layer
    a = int(255 * min(1.0, (INTRO_SECONDS - t) / .30))
    card = _paper_card(900, 560, (196, 38, 78))
    d = ImageDraw.Draw(card, "RGBA")
    d.text((450, 190), "WILDWECHSEL FM", font=_font(62, True), fill=(52, 34, 36, 255), anchor="mm")
    d.text((450, 300), TITLE, font=_font(46, True), fill=(196, 38, 78, 255), anchor="mm")
    d.text((450, 390), "Sechs Persönlichkeiten. Ein Waschbär.", font=_font(28),
           fill=(82, 58, 52, 255), anchor="mm")
    d.text((450, 470), "Lokaler Techniktest · keine Veröffentlichung", font=_font(22),
           fill=(112, 86, 72, 255), anchor="mm")
    card.putalpha(card.getchannel("A").point(lambda v: int(v * a / 255)))
    layer.alpha_composite(card, (90, 650))
    return layer


def _end_card(t: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    start = duration() - END_SECONDS
    if t < start:
        return layer
    u = min(1.0, (t - start) / .38)
    a = int(255 * u)
    d = ImageDraw.Draw(layer, "RGBA")
    d.rectangle((0, 0, OUT_SIZE[0], OUT_SIZE[1]), fill=(22, 15, 18, a))
    d.rounded_rectangle((84, 650, 996, 1270), radius=42,
                        fill=(241, 228, 196, a), outline=(196, 38, 78, a), width=9)
    d.rounded_rectangle((120, 690, 960, 770), radius=12, fill=(196, 38, 78, a))
    d.text((540, 730), "WILDWECHSEL FM", font=_font(44, True), fill=(250, 238, 210, a), anchor="mm")
    d.text((540, 895), "Bis zur", font=_font(54), fill=(52, 34, 36, a), anchor="mm")
    d.text((540, 975), "nächsten Folge!", font=_font(62, True), fill=(52, 34, 36, a), anchor="mm")
    d.text((540, 1085), "Ralle kommt zurück.", font=_font(34), fill=(120, 48, 64, a), anchor="mm")
    d.text((540, 1200), "Wildwechsel FM · lokale Produktion", font=_font(23),
           fill=(90, 70, 62, a), anchor="mm")
    return layer


def _nameplate(ego: Ego, t: float, start: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    if t < start - .05:
        return layer
    fade = min(1.0, (t - start + .05) / .25) * min(1.0, (start + 3.6 - t) / .35)
    if fade <= 0:
        return layer
    a = int(230 * fade)
    d = ImageDraw.Draw(layer, "RGBA")
    d.rounded_rectangle((60, 1490, 1020, 1650), radius=24, fill=(24, 17, 20, int(a * .88)))
    d.rectangle((60, 1490, 82, 1650), fill=(*ego.accent, a))
    d.text((112, 1530), ego.name, font=_font(42, True), fill=(250, 236, 208, a), anchor="lm")
    d.text((112, 1595), ego.tagline, font=_font(25), fill=(226, 205, 180, int(a * .9)), anchor="lm")
    return layer


def _portrait_card(ego: Ego, t: float, start: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    if ego.id == "klassisch" or t < start - .18 or t > start + .62:
        return layer
    u = min(1.0, max(0.0, (t - (start - .18)) / .18))
    fade = min(1.0, (start + .62 - t) / .16)
    a = int(255 * min(u, fade))
    card = _paper_card(560, 1180, ego.accent)
    card.alpha_composite(_portrait(ego).resize((520, 1100), Image.Resampling.LANCZOS), (20, 110))
    d = ImageDraw.Draw(card, "RGBA")
    d.text((280, 55), ego.name.upper(), font=_font(28, True), fill=(250, 238, 210, 255), anchor="mm")
    card.putalpha(card.getchannel("A").point(lambda v: int(v * a / 255)))
    x = round(520 + 250 * (1 - u))
    layer.alpha_composite(card, (x, 330))
    return layer


def _pose_at(t: float) -> tuple[Image.Image, int, int, float]:
    rig = load_rig()
    idx = min(len(EGO_ORDER) - 1, max(0, _line_index(t)))
    ego = EGOS[EGO_ORDER[idx]]
    start = _timeline()["lines"][idx]["start"]
    scale, feet, zoom, gesture_amp = SHOTS.get(ego.id, SHOTS["klassisch"])
    local = max(0.0, t - start)
    phase = local * 2 * math.pi * ego.tempo * 1.15
    gesture = .45 + gesture_amp * (.35 + .65 * abs(math.sin(phase * .75)))
    pose = rig.talking_pose(phase, _viseme_at(t), gesture, blink=_blink_at(t))
    pose.head = ego.head
    pose.arm_left = ego.arm_left + 5 * math.sin(phase * .9)
    pose.arm_right = ego.arm_right + 5 * math.sin(phase * .8 + 1.0)
    pose.body_angle = ego.lean + 1.2 * math.sin(phase * .45)
    pose.body_x = 3.0 * math.sin(phase * .38)
    pose.body_y = -2.0 + 2.0 * math.sin(phase * .8)
    if ego.id == "mechaniker":
        pose.arm_left = -36 + 2 * math.sin(phase)
        pose.arm_right = 34 - 2 * math.sin(phase)
        pose.leg_left = 2
        pose.leg_right = -2
    elif ego.id == "detektiv":
        pose.head_angle = 5.0 + 2.0 * math.sin(phase * .5)
        pose.body_angle = 5.0
    elif ego.id == "disco":
        pose.arm_right = -68 + 10 * math.sin(phase * 1.4)
        pose.leg_left = 6 * math.sin(phase)
        pose.leg_right = -6 * math.sin(phase)
        pose.body_angle = -2.0 + 3.0 * math.sin(phase)
    elif ego.id == "forscher":
        pose.head = "thinking"
        pose.arm_right = -34 + 4 * math.sin(phase)
        pose.arm_left = -26
        pose.head_angle = -3.0 + 2.0 * math.sin(phase * .6)
    return rig.render(pose), 540, feet, scale


def _grain(img: Image.Image, t: float) -> Image.Image:
    rng = np.random.default_rng(round(t * 100) + 17)
    grain = rng.normal(0, 2.2, (OUT_SIZE[1], OUT_SIZE[0], 1))
    arr = np.asarray(img).astype(np.float32) + grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def frame_at(t: float) -> Image.Image:
    if t < INTRO_SECONDS:
        img = _camera(_room_bg(), 1.06, .5, .52)
        card = _intro(t)
        img.paste(card, (0, 0), card)
        return _grain(img, t)
    if t >= duration() - END_SECONDS:
        img = _camera(_room_bg(), 1.02, .5, .5)
        card = _end_card(t)
        img.paste(card, (0, 0), card)
        return _grain(img, t)
    rig, cx, feet, scale = _pose_at(t)
    idx = min(len(EGO_ORDER) - 1, max(0, _line_index(t)))
    ego = EGOS[EGO_ORDER[idx]]
    line = _timeline()["lines"][idx]
    img = _camera(_room_bg(), 1.05, .5, .5)
    target_h = round(1040 * scale)
    box = rig.getbbox()
    if box:
        rig = rig.crop(box)
    w = max(1, round(rig.width * target_h / rig.height))
    rig = rig.resize((w, target_h), Image.Resampling.LANCZOS)
    img.paste(rig, (cx - w // 2, feet - target_h), rig)
    plate = _nameplate(ego, t, line["start"])
    img.paste(plate, (0, 0), plate)
    card = _portrait_card(ego, t, line["start"])
    img.paste(card, (0, 0), card)
    return _grain(img, t)


def _srt(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_voice(force: bool = False) -> dict:
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    meta = VOICE_DIR / "lipsync.json"
    if meta.is_file() and not force:
        return json.loads(meta.read_text(encoding="utf-8"))
    from tools.lipsync_de import build_timeline
    filters = [EGOS[name].voice_filter for name in EGO_ORDER]
    data = build_timeline(LINES, VOICE_DIR, model=MODEL, line_gap=.50,
                          intro=INTRO_SECONDS, voice_filters=filters)
    (VOICE_DIR / "captions.srt").write_text(
        "\n".join(f"{i+1}\n{_srt(line['start'])} --> {_srt(line['end'])}\n{line['text']}\n"
                  for i, line in enumerate(data["lines"])), encoding="utf-8")
    return data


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


def _music(n: int, rate: int) -> np.ndarray:
    t = np.arange(n) / rate
    total = n / rate
    chords = [(110.0, 164.81, 220.0), (87.31, 130.81, 174.61),
              (130.81, 196.0, 261.63), (98.0, 146.83, 196.0)]
    out = np.zeros(n, dtype=np.float32)
    bar = max(1.0, total / len(chords))
    for i, chord in enumerate(chords):
        local = np.clip((t - i * bar) / bar, 0, 1)
        env = np.sin(np.pi * local) ** .7
        for f in chord:
            out += .008 * env * np.sin(2 * math.pi * f * t + .4 * i)
    return out.astype(np.float32)


def _sfx(n: int, rate: int) -> np.ndarray:
    t = np.arange(n) / rate
    out = np.zeros(n, dtype=np.float32)
    for i, line in enumerate(_timeline().get("lines", [])[1:], start=1):
        at = max(0.0, line["start"] - .18)
        u = np.clip((t - at) / .22, 0, 1)
        out += .06 * np.sin(2 * math.pi * (260 + 120 * i) * t) * np.sin(np.pi * u) * (u < 1)
    return out.astype(np.float32)


def build_audio(force: bool = False) -> Path:
    PROJECT.mkdir(parents=True, exist_ok=True)
    mix_path = PROJECT / "mix.wav"
    if mix_path.is_file() and not force:
        return mix_path
    build_voice(force=force)
    voice, vrate = _read_wav(VOICE_DIR / "voice.wav")
    rate = 48000
    n = round(duration() * rate)
    voice = _resample(voice, vrate, rate)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    t = np.arange(n) / rate
    music = _music(n, rate)
    sfx = _sfx(n, rate)
    speech = np.zeros(n, dtype=bool)
    for line in _timeline().get("lines", []):
        speech |= (t >= line["start"] - .08) & (t <= line["end"] + .08)
    duck = np.where(speech, .40, 1.0).astype(np.float32)
    mix = voice * .98 + music * duck + sfx
    stereo = np.stack([mix + .08 * music, mix - .08 * music], axis=1)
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
    total = round(duration() * FPS)
    if force or not (frames / f"frame_{total - 1:05d}.png").is_file():
        for i in range(total):
            frame_at(i / FPS).save(frames / f"frame_{i:05d}.png", compress_level=1)
    build_audio(force=force)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [_ffmpeg(), "-y", "-nostdin", "-framerate", str(FPS),
           "-i", str(frames / "frame_%05d.png"), "-i", str(PROJECT / "mix.wav"),
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-shortest", "-movflags", "+faststart", str(OUTPUT)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    publish()
    return OUTPUT


def publish() -> Path:
    PROJECT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(OUTPUT, PROJECT / "final.mp4")
    frame_at(2.0).save(PROJECT / "thumbnail.jpg", quality=92)
    meta = {
        "id": PROJECT.name,
        "title": "Ralle – Alter-Ego-Studio",
        "duration": duration(),
        "size": list(OUT_SIZE),
        "fps": FPS,
        "format": "9:16",
        "notes": "Sechs freigegebene Alter-Ego-Panels als Casting-Karten; Ralle-Körper animiert mit 2D-Rig; lokale Piper-Stimmen mit DSP-Farben.",
    }
    (PROJECT / "project.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8")
    return PROJECT


def export_profiles(master: Path | None = None) -> list[Path]:
    master = master or OUTPUT
    out = []
    for name, bitrate in (("tiktok", "6M"), ("youtube", "12M")):
        target = OUTPUT.with_name(f"wildwechsel-ralle-alter-ego-studio-{name}.mp4")
        subprocess.run([_ffmpeg(), "-y", "-nostdin", "-loglevel", "error", "-i", str(master),
                        "-c:v", "libx264", "-preset", "medium", "-b:v", bitrate,
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", str(target)], check=True)
        out.append(target)
    return out


def make_contact(path: Path | None = None) -> Path:
    times = [0.5, 1.2, 2.2, 4.0, 5.5, 8.0, 10.5, 12.5, 15.0, 17.0, 18.5, 19.5]
    thumbs = []
    for t in times:
        im = frame_at(t)
        im.thumbnail((300, 533), Image.Resampling.LANCZOS)
        thumbs.append((t, im))
    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 310, rows * 570), (18, 14, 20))
    d = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(thumbs):
        x, y = (i % cols) * 310 + 5, (i // cols) * 570 + 5
        sheet.paste(im, (x, y))
        d.text((x + 4, y + 540), f"{t:.1f}s", fill=(225, 215, 195))
    path = path or OUTPUT.with_name("wildwechsel-ralle-alter-ego-studio-contact.jpg")
    sheet.save(path, quality=92)
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description="Ralle alter-ego studio episode")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--profiles", action="store_true")
    ap.add_argument("--contact", action="store_true")
    ap.add_argument("--still", type=float)
    args = ap.parse_args()
    if args.still is not None:
        target = PROJECT / f"still-{args.still:04.1f}.jpg"
        frame_at(args.still).convert("RGB").save(target, quality=94)
        print(target)
    elif args.profiles:
        print("\n".join(str(p) for p in export_profiles()))
    elif args.contact:
        print(make_contact())
    else:
        print(render(force=args.force))


if __name__ == "__main__":
    main()
