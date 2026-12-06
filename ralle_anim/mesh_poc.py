"""5-second technical proof for the seamless 2D mesh pipeline.

No title cards, no subtitles, no slideshow shots and no camera moves.  Ralle
stays in one continuous take: he sits on the couch, looks around, stands up,
reacts and speaks one German line.  The approved background plate and the
approved character sheets are the only artwork inputs.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .config import ASSETS, ROOT, ensure_dirs
from .mesh_character import character_texture
from .mesh_rig import REST, GlassPose, build_mesh, deform, interpolate_keys, warp

WIDTH, HEIGHT = 1080, 1920
FPS = 30
DURATION = 5.0
CHAR_POS = (122, 300)
BACKGROUND = ASSETS / "backgrounds" / "living-room.jpg"
VOICE_MODEL = ROOT / "models" / "voice.onnx"
OUT = ROOT / "output" / "mesh-poc"

LINE = "Mann, ey. Immer diese Kontakte!"


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    fallback = Path.home() / ".local" / "bin" / "ffmpeg"
    if fallback.is_file():
        return str(fallback)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # pragma: no cover - environment dependent
        raise RuntimeError("ffmpeg not found") from exc


def _procedural_floor(width: int, height: int) -> Image.Image:
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    base = np.empty((height, width, 3), np.float32)
    base[:] = (101, 59, 33)
    grain = (np.sin(xx * 0.042 + np.sin(yy * 0.010) * 2.2) * 8.0
             + np.sin(xx * 0.011 + yy * 0.061) * 5.0
             + np.random.default_rng(7).normal(0, 2.0, (height, width)))
    base += grain[:, :, None]
    for i in range(-8, 15):
        x = int(width / 2 + i * 81)
        if 0 <= x < width:
            base[:, max(0, x - 2):min(width, x + 2)] = (48, 27, 18)
    for y in range(0, height, 104):
        base[y:y + 2, :] = (54, 31, 21)
    floor = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    return floor.filter(ImageFilter.GaussianBlur(1.6)).convert("RGBA")


def build_background() -> Image.Image:
    """Approved living-room plate, extended with a quiet floor and rug.

    The generated floor is set dressing only; Ralle himself is never redrawn.
    The rug also gives the feet a believable contact area and covers the cut
    where the original table starts.
    """
    plate = Image.open(BACKGROUND).convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).convert("RGBA")
    floor = _procedural_floor(WIDTH, 700)
    # Soft couch shadow across the old table edge hides the crop line.
    seam = Image.new("RGBA", (WIDTH, 230), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seam)
    for i in range(230):
        a = int(150 * (1.0 - abs(i - 40) / 190.0) ** 2)
        sd.line((0, i, WIDTH, i), fill=(12, 7, 5, max(0, a)))
    seam = seam.filter(ImageFilter.GaussianBlur(22))
    plate.alpha_composite(seam, (0, 1110))
    fa = np.asarray(floor.getchannel("A")).astype(np.float32).copy()
    ramp = np.clip(np.linspace(0.0, 1.0, floor.height, dtype=np.float32) / 0.16, 0.0, 1.0)
    fa = (fa * ramp[:, None]).astype(np.uint8)
    floor.putalpha(Image.fromarray(fa, "L"))
    plate.alpha_composite(floor, (0, 1200))

    rug = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rug)
    rd.ellipse((80, 1400, 1000, 1888), fill=(87, 34, 38, 255))
    rd.ellipse((112, 1430, 968, 1858), outline=(167, 116, 77, 255), width=7)
    rd.ellipse((145, 1462, 935, 1828), outline=(122, 48, 53, 255), width=4)
    for i in range(-800, 800, 90):
        rd.line((540 + i, 1462, 540 + i + 250, 1828), fill=(103, 41, 45, 90), width=3)
    rug = rug.filter(ImageFilter.GaussianBlur(1.2))
    plate.alpha_composite(rug, (0, 0))
    return plate


def _pose(**changes: tuple[float, float]) -> dict[str, tuple[float, float]]:
    out = dict(REST)
    out.update(changes)
    return out


SEATED = _pose(
    root=(430, 806), chest=(500, 676), neck=(522, 598), head=(576, 464),
    shoulder_l=(408, 672), elbow_l=(344, 750), hand_l=(366, 824),
    shoulder_r=(590, 668), elbow_r=(688, 752), hand_r=(652, 824),
    hip_l=(398, 806), knee_l=(456, 906), hip_r=(478, 806), knee_r=(528, 906),
    tail0=(332, 822), tail1=(224, 874), tail2=(140, 956), tail3=(98, 1050),
)

KEYS: list[tuple[float, dict[str, tuple[float, float]]]] = [
    (0.00, SEATED),
    (0.34, SEATED),
    (0.48, _pose(
        root=(430, 824), chest=(510, 694), neck=(532, 616), head=(592, 492),
        shoulder_l=(412, 690), elbow_l=(346, 766), hand_l=(370, 840),
        shoulder_r=(596, 686), elbow_r=(694, 768), hand_r=(658, 840),
        hip_l=(398, 824), knee_l=(462, 928), hip_r=(478, 824), knee_r=(534, 928),
        tail0=(330, 838), tail1=(222, 890), tail2=(138, 970), tail3=(96, 1060),
    )),
    (0.63, _pose(
        root=(430, 806), chest=(492, 660), neck=(512, 580), head=(566, 438),
        shoulder_l=(402, 658), elbow_l=(338, 734), hand_l=(360, 810),
        shoulder_r=(586, 654), elbow_r=(684, 736), hand_r=(648, 810),
        hip_l=(398, 806), knee_l=(448, 900), hip_r=(478, 806), knee_r=(520, 900),
        tail0=(334, 820), tail1=(226, 872), tail2=(142, 954), tail3=(100, 1048),
    )),
    (1.02, _pose(
        root=(430, 780), chest=(455, 578), neck=(475, 500), head=(518, 342),
        shoulder_l=(362, 570), elbow_l=(296, 650), hand_l=(318, 738),
        shoulder_r=(552, 568), elbow_r=(658, 652), hand_r=(632, 738),
        hip_l=(396, 780), knee_l=(388, 930), hip_r=(480, 780), knee_r=(508, 930),
        tail0=(338, 800), tail1=(230, 854), tail2=(146, 936), tail3=(104, 1032),
    )),
    (1.26, _pose(
        root=(430, 764), chest=(436, 520), neck=(456, 438), head=(494, 258),
        shoulder_l=(348, 522), elbow_l=(282, 616), hand_l=(306, 718),
        shoulder_r=(538, 520), elbow_r=(646, 618), hand_r=(620, 718),
        hip_l=(394, 776), knee_l=(382, 934), hip_r=(482, 776), knee_r=(500, 934),
        tail0=(340, 790), tail1=(232, 846), tail2=(148, 928), tail3=(106, 1024),
    )),
    (1.48, _pose(
        root=(430, 780), chest=(430, 540), neck=(452, 452), head=(500, 278),
        hip_l=(394, 782), knee_l=(380, 945), hip_r=(481, 782), knee_r=(500, 945),
        tail0=(340, 805), tail1=(232, 860), tail2=(145, 946), tail3=(102, 1048),
    )),
    (1.68, _pose(
        root=(430, 781), chest=(425, 542), neck=(444, 454), head=(484, 286),
        shoulder_l=(342, 537), elbow_l=(280, 626), hand_l=(304, 727),
        shoulder_r=(533, 537), elbow_r=(648, 626), hand_r=(624, 727),
        tail0=(340, 806), tail1=(232, 861), tail2=(145, 947), tail3=(102, 1049),
    )),
    (1.92, _pose(
        root=(430, 780), chest=(430, 541), neck=(452, 452), head=(505, 281),
    )),
    (2.13, _pose(
        root=(430, 779), chest=(437, 539), neck=(459, 450), head=(520, 284),
        shoulder_l=(346, 534), elbow_l=(283, 624), hand_l=(307, 725),
        shoulder_r=(537, 534), elbow_r=(651, 624), hand_r=(627, 725),
    )),
    (2.34, _pose(
        root=(430, 780), chest=(430, 540), neck=(452, 452), head=(505, 282),
    )),
    (2.48, _pose(
        root=(430, 790), chest=(454, 558), neck=(472, 470), head=(518, 318),
        shoulder_l=(341, 550), elbow_l=(278, 640), hand_l=(302, 738),
        shoulder_r=(538, 550), elbow_r=(650, 640), hand_r=(626, 738),
    )),
    (2.62, _pose(
        root=(430, 786), chest=(448, 550), neck=(466, 462), head=(512, 304),
        shoulder_l=(338, 544), elbow_l=(276, 636), hand_l=(300, 736),
        shoulder_r=(535, 544), elbow_r=(648, 636), hand_r=(624, 736),
    )),
    (2.78, _pose(
        root=(430, 782), chest=(432, 542), neck=(454, 454), head=(501, 282),
    )),
    (3.00, _pose(
        root=(430, 781), chest=(431, 542), neck=(453, 454), head=(502, 283),
    )),
    (3.65, _pose(
        root=(430, 779), chest=(428, 538), neck=(450, 450), head=(498, 278),
    )),
    (4.20, _pose(
        root=(430, 780), chest=(432, 542), neck=(454, 454), head=(504, 285),
    )),
    (4.80, _pose(
        root=(430, 780), chest=(430, 540), neck=(452, 452), head=(500, 278),
    )),
    (5.00, _pose(
        root=(430, 780), chest=(430, 540), neck=(452, 452), head=(500, 278),
    )),
]

SQUASH = [
    (0.0, 1.0), (0.30, 1.0), (0.48, 0.955), (0.66, 0.99), (1.02, 1.035),
    (1.26, 0.985), (1.50, 1.0), (2.46, 0.965), (2.62, 1.02), (2.80, 1.0),
    (5.0, 1.0),
]


def _ease(t: float, a: float, b: float) -> float:
    x = min(1.0, max(0.0, (t - a) / max(1e-6, b - a)))
    return x * x * (3.0 - 2.0 * x)


def _blend(a: Image.Image, b: Image.Image, u: float) -> Image.Image:
    u = min(1.0, max(0.0, u))
    return Image.blend(a.convert("RGBA"), b.convert("RGBA"), u)


def expression_texture(t: float, mouth: str | None = None) -> Image.Image:
    if t < 2.38:
        return character_texture("neutral", mouth)
    if t < 2.58:
        return _blend(character_texture("neutral", mouth), character_texture("angry", mouth),
                      _ease(t, 2.38, 2.50))
    if t < 2.68:
        return character_texture("angry", mouth)
    if t < 2.84:
        return _blend(character_texture("angry", mouth), character_texture("sad", mouth),
                      _ease(t, 2.68, 2.82))
    return character_texture("sad", mouth)


def _mouth_name(viseme: str) -> str | None:
    return None if viseme.upper() == "REST" else viseme.lower()


def texture_at(t: float, timeline: dict) -> Image.Image:
    from tools.lipsync_de import viseme_at

    current, nxt, u = viseme_at(timeline, t)
    if current.upper() == "REST" and nxt.upper() == "REST":
        return expression_texture(t)
    if u <= 0.0:
        return expression_texture(t, _mouth_name(current))
    a = expression_texture(t, _mouth_name(current))
    b = expression_texture(t, _mouth_name(nxt))
    return _blend(a, b, u)


def _mix_audio(voice: Path, target: Path) -> None:
    """Add a quiet room tone and two physical sounds; all generated locally."""
    with wave.open(str(voice), "rb") as src:
        rate = src.getframerate()
        channels = src.getnchannels()
        width = src.getsampwidth()
        raw = src.readframes(src.getnframes())
    if width != 2:
        raise ValueError("expected 16-bit voice wav")
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if channels == 2:
        data = data.reshape(-1, 2).mean(axis=1)
    n = data.size
    tt = np.arange(n, dtype=np.float32) / rate
    rng = np.random.default_rng(11)
    room = rng.normal(0.0, 0.0045, n).astype(np.float32)
    room += 0.0025 * np.sin(2 * np.pi * 49.0 * tt).astype(np.float32)
    # couch creak while standing, and a small jacket/body thump on the reaction
    creak = np.zeros(n, dtype=np.float32)
    start = int(0.48 * rate)
    length = min(n - start, int(0.65 * rate))
    if length > 0:
        e = np.linspace(0, 1, length, dtype=np.float32)
        creak[start:start + length] = (0.035 * np.sin(2 * np.pi * (85 + 70 * e) * e * 0.3)
                                       * np.exp(-3.0 * e))
    thump = np.zeros(n, dtype=np.float32)
    start = int(2.46 * rate)
    length = min(n - start, int(0.22 * rate))
    if length > 0:
        e = np.linspace(0, 1, length, dtype=np.float32)
        thump[start:start + length] = 0.10 * np.sin(2 * np.pi * 72 * e) * np.exp(-8 * e)
    mix = np.clip(data + room + creak + thump, -1.0, 1.0)
    pcm = (mix * 32767.0).astype(np.int16)
    with wave.open(str(target), "wb") as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(rate)
        dst.writeframes(pcm.tobytes())


def _grade(frame: Image.Image, rng: np.random.Generator) -> Image.Image:
    rgb = np.asarray(frame.convert("RGB")).astype(np.float32)
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    vignette = np.clip(1.0 - 0.30 * (nx * nx + ny * ny), 0.52, 1.0)
    rgb *= vignette[:, :, None]
    grain = rng.normal(0.0, 2.2, (h, w, 1)).astype(np.float32)
    rgb = np.clip(rgb + grain, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def render(out: Path, keep_stills: bool = True) -> dict:
    ensure_dirs()
    out.mkdir(parents=True, exist_ok=True)
    from tools.lipsync_de import build_timeline

    timeline = build_timeline([LINE], out, VOICE_MODEL, intro=2.85, total=DURATION)
    mixed = out / "mix.wav"
    _mix_audio(out / "voice.wav", mixed)
    (out / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")

    base = build_background()
    base.convert("RGB").save(out / "background.jpg", quality=95)
    tex = character_texture("neutral")
    mesh = build_mesh(*tex.size)
    total = int(round(DURATION * FPS))
    rng = np.random.default_rng(4242)
    still_times = [0.25, 0.85, 1.30, 1.75, 2.50, 3.55]
    stills: list[Image.Image] = []

    mp4 = out / "ralle-mesh-poc-5s.mp4"
    cmd = [
        _ffmpeg(), "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
        "-i", str(mixed), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
        "-movflags", "+faststart", str(mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(total):
            t = i / FPS
            pose = interpolate_keys(KEYS, t, SQUASH)
            posed = deform(mesh, pose)
            char = warp(texture_at(t, timeline), mesh, posed)
            char = ImageEnhance.Color(char).enhance(1.035)
            char = ImageEnhance.Contrast(char).enhance(1.015)
            frame = base.copy()
            shadow = Image.new("RGBA", char.size, (0, 0, 0, 0))
            shadow.putalpha(char.getchannel("A").point(lambda v: int(v * 0.34)))
            shadow = shadow.filter(ImageFilter.GaussianBlur(17))
            frame.alpha_composite(shadow, (CHAR_POS[0] + 24, CHAR_POS[1] + 44))
            frame.alpha_composite(char, CHAR_POS)
            graded = _grade(frame, rng)
            proc.stdin.write(graded.tobytes())
            if keep_stills and any(abs(t - s) < 0.5 / FPS for s in still_times):
                stills.append(graded.copy())
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        code = proc.wait()
        if code != 0:
            raise RuntimeError(f"ffmpeg failed: {err[-2000:]}")
    finally:
        if proc.poll() is None:
            proc.kill()

    contact = out / "mesh-poc-contact.jpg"
    if stills:
        cols = 3
        rows = (len(stills) + cols - 1) // cols
        sheet = Image.new("RGB", (WIDTH // 2 * cols, HEIGHT // 2 * rows), (16, 12, 16))
        for idx, still in enumerate(stills):
            thumb = still.resize((WIDTH // 2, HEIGHT // 2), Image.Resampling.LANCZOS)
            sheet.paste(thumb, ((idx % cols) * WIDTH // 2, (idx // cols) * HEIGHT // 2))
        sheet.save(contact, quality=94)
    report = {
        "video": str(mp4),
        "duration": DURATION,
        "fps": FPS,
        "size": [WIDTH, HEIGHT],
        "frames": total,
        "audio": str(mixed),
        "line": LINE,
        "visemes": len(timeline["visemes"]),
        "contact_sheet": str(contact),
        "bytes": mp4.stat().st_size,
    }
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
    return report


def still(t: float, out_path: Path) -> None:
    from tools.lipsync_de import build_timeline

    tmp = out_path.parent / "_timeline"
    tmp.mkdir(parents=True, exist_ok=True)
    timeline = build_timeline([LINE], tmp, VOICE_MODEL, intro=2.85, total=DURATION)
    base = build_background()
    tex = character_texture("neutral")
    mesh = build_mesh(*tex.size)
    pose = interpolate_keys(KEYS, t, SQUASH)
    char = warp(texture_at(t, timeline), mesh, deform(mesh, pose))
    frame = base.copy()
    shadow = Image.new("RGBA", char.size, (0, 0, 0, 0))
    shadow.putalpha(char.getchannel("A").point(lambda v: int(v * 0.34)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(17))
    frame.alpha_composite(shadow, (CHAR_POS[0] + 24, CHAR_POS[1] + 44))
    frame.alpha_composite(char, CHAR_POS)
    _grade(frame, np.random.default_rng(1)).save(out_path, quality=95)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT), type=Path)
    ap.add_argument("--still", type=float, default=None, help="render one PNG at this time")
    args = ap.parse_args(argv)
    if args.still is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        still(args.still, args.out / f"still-{args.still:.2f}.png")
        print(args.out / f"still-{args.still:.2f}.png")
        return 0
    report = render(args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
