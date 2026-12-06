"""Script-driven episode renderer for the Ralle 2D rig.

A very small, phone-friendly script format:

    TITLE: Kaffee und Kontaktprobleme
    EGO klassisch
    LINE Ich bin Ralle. Und ich kann jeder sein.
    EGO forscher
    LINE Bitte die Mattscheibe polieren!
    GESTURE point
    EGO mechaniker
    LINE Dat Ding hat wieder Kontaktprobleme.

Each LINE is synthesized locally with Piper, timed by ``tools.lipsync_de``,
and performed by the approved cutout rig. No cloud API and no publication.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import wave
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .config import FPS, ROOT
from .egos import EGOS, Ego, get_ego
from .rig2d import load_rig
from .tv_transition import _camera, _font, _room_bg

OUT_SIZE = (1080, 1920)
MODEL = ROOT / "models" / "voice.onnx"
INTRO_SECONDS = 1.0
END_SECONDS = 1.5
DEFAULT_SCRIPT = """TITLE: Kaffee und Kontaktprobleme
EGO klassisch
LINE Ich bin Ralle. Und ich kann jeder sein.
EGO forscher
LINE Bitte die Mattscheibe polieren!
EGO mechaniker
LINE Dat Ding hat wieder Kontaktprobleme.
EGO detektiv
LINE Der Chipdieb war der Fernseher. Fall gelöst.
EGO klassisch
LINE Wildwechsel FM. Bleibt dran.
"""


@dataclass
class Beat:
    ego: str
    text: str
    gesture: str = "talk"
    expression: str | None = None
    pause: float = 0.0


@dataclass
class Script:
    title: str
    beats: list[Beat] = field(default_factory=list)


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _clean(text: str) -> str:
    return text.strip().strip('"').strip("'").strip()


def parse_script(text: str) -> Script:
    script = Script(title="Ralle – neue Folge")
    ego = "klassisch"
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition(" ")
        key = key.upper().rstrip(":")
        value = _clean(value)
        if key == "TITLE" and value:
            script.title = value[:80]
        elif key == "EGO" and value:
            if value.lower() not in EGOS:
                raise ValueError(f"Unbekanntes Alter Ego: {value}")
            ego = value.lower()
        elif key == "LINE" and value:
            script.beats.append(Beat(ego=ego, text=value))
        elif key == "GESTURE" and value and script.beats:
            script.beats[-1].gesture = value.lower()
        elif key == "EXPRESSION" and value and script.beats:
            script.beats[-1].expression = value.lower()
        elif key == "PAUSE" and script.beats:
            try:
                script.beats[-1].pause = max(0.0, min(2.0, float(value)))
            except ValueError:
                pass
    if not script.beats:
        raise ValueError("Drehbuch enthält keine LINE-Zeile.")
    if len(script.beats) > 12:
        raise ValueError("Maximal 12 gesprochene Zeilen pro Folge.")
    return script


def _project_paths(project_id: str) -> tuple[Path, Path]:
    safe = re.sub(r"[^a-z0-9-]+", "-", project_id.lower()).strip("-") or "rig-folge"
    base = ROOT / "productions" / safe
    output = ROOT / "output" / f"wildwechsel-{safe}.mp4"
    return base, output


@lru_cache(maxsize=4)
def _timeline(project_dir: str) -> dict:
    path = Path(project_dir) / "voice" / "lipsync.json"
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def _srt(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_voice(script: Script, project_dir: Path, force: bool = False) -> dict:
    voice_dir = project_dir / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    meta = voice_dir / "lipsync.json"
    if meta.is_file() and not force:
        return json.loads(meta.read_text(encoding="utf-8"))
    from tools.lipsync_de import build_timeline
    lines = [beat.text for beat in script.beats]
    filters = [get_ego(beat.ego).voice_filter for beat in script.beats]
    data = build_timeline(lines, voice_dir, model=MODEL, line_gap=.38,
                          intro=INTRO_SECONDS, voice_filters=filters)
    (voice_dir / "captions.srt").write_text(
        "\n".join(f"{i+1}\n{_srt(line['start'])} --> {_srt(line['end'])}\n{line['text']}\n"
                  for i, line in enumerate(data["lines"])), encoding="utf-8")
    (project_dir / "script.txt").write_text(
        f"TITLE: {script.title}\n" + "\n".join(
            f"EGO {b.ego}\nLINE {b.text}\nGESTURE {b.gesture}" for b in script.beats) + "\n",
        encoding="utf-8")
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
    chords = [(110.0, 164.81, 220.0), (87.31, 130.81, 174.61),
              (130.81, 196.0, 261.63), (98.0, 146.83, 196.0)]
    out = np.zeros(n, dtype=np.float32)
    bar = max(1.0, (n / rate) / len(chords))
    for i, chord in enumerate(chords):
        local = np.clip((t - i * bar) / bar, 0, 1)
        env = np.sin(np.pi * local) ** .7
        for f in chord:
            out += .008 * env * np.sin(2 * math.pi * f * t + .4 * i)
    return out.astype(np.float32)


def _audio(script: Script, project_dir: Path, duration: float, force: bool = False) -> Path:
    target = project_dir / "mix.wav"
    if target.is_file() and not force:
        return target
    data = build_voice(script, project_dir, force=force)
    voice, vrate = _read_wav(project_dir / "voice" / "voice.wav")
    rate = 48000
    n = round(duration * rate)
    voice = _resample(voice, vrate, rate)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    t = np.arange(n) / rate
    music = _music(n, rate)
    speech = np.zeros(n, dtype=bool)
    for line in data.get("lines", []):
        speech |= (t >= line["start"] - .08) & (t <= line["end"] + .08)
    duck = np.where(speech, .40, 1.0).astype(np.float32)
    mix = voice * .98 + music * duck
    stereo = np.stack([mix + .08 * music, mix - .08 * music], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo *= min(1.0, .92 / peak)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(str(target), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())
    return target


def _blink(t: float) -> float:
    for center in (2.0, 4.2, 6.4, 8.6, 10.8, 13.0):
        d = abs(t - center)
        if d < .09:
            return 1.0 - d / .09
    return 0.0


def _beat_at(data: dict, t: float) -> tuple[int, dict]:
    lines = data.get("lines", [])
    for i, line in enumerate(lines):
        if line["start"] <= t < line["end"] + .20:
            return i, line
    for i in range(len(lines) - 1, -1, -1):
        if t >= lines[i]["end"]:
            return i, lines[i]
    return 0, lines[0]


def _nameplate(ego: Ego, text: str, t: float, start: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    fade = min(1.0, max(0.0, (t - start + .08) / .20)) * min(1.0, max(0.0, (start + 3.4 - t) / .35))
    if fade <= 0:
        return layer
    a = int(230 * fade)
    d = ImageDraw.Draw(layer, "RGBA")
    d.rounded_rectangle((60, 1480, 1020, 1660), radius=24, fill=(24, 17, 20, int(a * .88)))
    d.rectangle((60, 1480, 82, 1660), fill=(*ego.accent, a))
    d.text((112, 1525), ego.name, font=_font(40, True), fill=(250, 236, 208, a), anchor="lm")
    d.text((112, 1592), text[:58], font=_font(23), fill=(226, 205, 180, int(a * .9)), anchor="lm")
    return layer


def _end_card(t: float, duration: float) -> Image.Image:
    layer = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
    start = duration - END_SECONDS
    if t < start:
        return layer
    a = int(255 * min(1.0, (t - start) / .35))
    d = ImageDraw.Draw(layer, "RGBA")
    d.rectangle((0, 0, OUT_SIZE[0], OUT_SIZE[1]), fill=(22, 15, 18, a))
    d.rounded_rectangle((84, 660, 996, 1260), radius=42,
                        fill=(241, 228, 196, a), outline=(196, 38, 78, a), width=9)
    d.text((540, 800), "WILDWECHSEL FM", font=_font(44, True), fill=(196, 38, 78, a), anchor="mm")
    d.text((540, 940), "Bis zur", font=_font(50), fill=(52, 34, 36, a), anchor="mm")
    d.text((540, 1010), "nächsten Folge!", font=_font(58, True), fill=(52, 34, 36, a), anchor="mm")
    d.text((540, 1120), "Ralle kommt zurück.", font=_font(32), fill=(120, 48, 64, a), anchor="mm")
    return layer


def export_profiles(master: Path, base: Path, progress=None) -> dict:
    targets = {}
    for name, bitrate in (("tiktok", "6M"), ("youtube", "12M")):
        target = base / f"final-{name}.mp4"
        subprocess.run([_ffmpeg(), "-y", "-nostdin", "-loglevel", "error", "-i", str(master),
                        "-c:v", "libx264", "-preset", "medium", "-b:v", bitrate,
                        "-maxrate", bitrate, "-bufsize", "12M", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(target)],
                       check=True)
        targets[name] = f"/media/{base.name}/final-{name}.mp4"
    if progress:
        progress(.98, "TikTok- und YouTube-Fassung sind fertig")
    return targets


def render_script(script: Script, project_id: str, force: bool = False,
                  progress=None, profiles: bool = True) -> dict:
    base, output = _project_paths(project_id)
    base.mkdir(parents=True, exist_ok=True)
    data = build_voice(script, base, force=force)
    duration = round(float(data["duration"]) + END_SECONDS, 3)
    if progress:
        progress(.08, "Stimme und Lippen sind getimt")
    mix = _audio(script, base, duration, force=force)
    frames = base / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    total = round(duration * FPS)
    rig = load_rig()
    for i in range(total):
        t = i / FPS
        if t < INTRO_SECONDS:
            img = _camera(_room_bg(), 1.04, .5, .5)
            card = Image.new("RGBA", OUT_SIZE, (0, 0, 0, 0))
            d = ImageDraw.Draw(card, "RGBA")
            d.rounded_rectangle((90, 700, 990, 1210), radius=30, fill=(241, 228, 196, 255),
                                outline=(42, 31, 34, 255), width=8)
            d.text((540, 800), "WILDWECHSEL FM", font=_font(52, True), fill=(196, 38, 78, 255), anchor="mm")
            d.text((540, 920), script.title[:34], font=_font(40, True), fill=(52, 34, 36, 255), anchor="mm")
            d.text((540, 1040), "Lokale Rig-Folge", font=_font(26), fill=(112, 86, 72, 255), anchor="mm")
            d.text((540, 1120), "iPhone-Drehbuch · CPU-Render", font=_font(22),
                   fill=(140, 108, 88, 255), anchor="mm")
            img.paste(card, (0, 0), card)
        elif t >= duration - END_SECONDS:
            img = _camera(_room_bg(), 1.02, .5, .5)
            card = _end_card(t, duration)
            img.paste(card, (0, 0), card)
        else:
            idx, line = _beat_at(data, t)
            beat = script.beats[idx]
            ego = get_ego(beat.ego)
            local = max(0.0, t - line["start"])
            phase = local * 2 * math.pi * ego.tempo * 1.15
            viseme = "rest"
            for seg in data.get("visemes", []):
                if seg["start"] <= t < seg["end"]:
                    viseme = str(seg["viseme"]).lower()
                    break
            pose = rig.talking_pose(phase, viseme, .45 + .35 * abs(math.sin(phase * .8)),
                                    blink=_blink(t))
            pose.head = ego.head
            pose.arm_left = ego.arm_left + 5 * math.sin(phase * .9)
            pose.arm_right = ego.arm_right + 5 * math.sin(phase * .8 + 1.0)
            pose.body_angle = ego.lean + 1.2 * math.sin(phase * .45)
            pose.body_x = 3 * math.sin(phase * .38)
            if beat.expression and beat.expression in {
                    "neutral", "angry", "skeptical", "laugh", "surprised",
                    "smug", "sly", "sad", "thinking"}:
                pose.head = beat.expression
            if beat.gesture == "wave":
                pose.arm_right = -62 + 12 * math.sin(phase * 2.2)
            elif beat.gesture == "point":
                pose.arm_right = -46 + 5 * math.sin(phase * 1.5)
            elif beat.gesture == "shrug":
                pose.arm_left, pose.arm_right = -34, 34
                pose.body_angle = 3 * math.sin(phase * .6)
            image = rig.render(pose)
            img = _camera(_room_bg(), 1.05, .5, .5)
            target_h = round(1040 * (1.12 if idx % 3 else 1.02))
            box = image.getbbox()
            if box:
                image = image.crop(box)
            w = max(1, round(image.width * target_h / image.height))
            image = image.resize((w, target_h), Image.Resampling.LANCZOS)
            feet = 1800 if idx % 3 else 1770
            img.paste(image, (540 - w // 2, feet - target_h), image)
            plate = _nameplate(ego, line["text"], t, line["start"])
            img.paste(plate, (0, 0), plate)
        rng = np.random.default_rng(i + 41)
        grain = rng.normal(0, 2.0, (OUT_SIZE[1], OUT_SIZE[0], 1))
        arr = np.asarray(img).astype(np.float32) + grain
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(
            frames / f"frame_{i:05d}.png", compress_level=1)
        if progress and i % 12 == 0:
            progress(.15 + .72 * i / total, f"Frame {i + 1} von {total}")
    if progress:
        progress(.90, "MP4 wird encodiert")
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([_ffmpeg(), "-y", "-nostdin", "-framerate", str(FPS),
                    "-i", str(frames / "frame_%05d.png"), "-i", str(mix),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", "-movflags", "+faststart", str(output)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy2(output, base / "final.mp4")
    if (base / "voice" / "captions.srt").is_file():
        shutil.copy2(base / "voice" / "captions.srt", base / "captions.srt")
    profile_links = export_profiles(output, base, progress) if profiles else {}
    Image.open(frames / "frame_00024.png").convert("RGB").save(base / "thumbnail.jpg", quality=92)
    meta = {
        "id": base.name,
        "title": script.title,
        "duration": duration,
        "size": list(OUT_SIZE),
        "fps": FPS,
        "format": "9:16",
        "beats": [{"ego": b.ego, "text": b.text, "gesture": b.gesture} for b in script.beats],
        "notes": "Drehbuchgesteuerte Rig-Folge; lokale Piper-Stimmen, keine Cloud, keine Veröffentlichung.",
    }
    (base / "project.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    if progress:
        progress(1.0, "Fertig")
    return {"id": base.name, "video": f"/media/{base.name}/final.mp4",
            "duration": duration, "size": list(OUT_SIZE), "title": script.title,
            **profile_links}


def main() -> None:
    ap = argparse.ArgumentParser(description="Drehbuchgesteuerte Ralle-Rig-Folge")
    ap.add_argument("--script", type=Path)
    ap.add_argument("--id", default="rig-drehbuch-test")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-profiles", action="store_true")
    args = ap.parse_args()
    text = args.script.read_text(encoding="utf-8") if args.script else DEFAULT_SCRIPT
    script = parse_script(text)
    print(json.dumps(render_script(script, args.id, force=args.force,
                                   profiles=not args.no_profiles),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
