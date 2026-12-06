"""Technical dissolve between the approved realistic and cartoon Ralle plates.

The realistic plates are explicitly *not* final character approvals. This
module is a technical test only: it cross-dissolves two approved source images
through a CRT-static wipe. It never redraws Ralle.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .config import FPS, ROOT
from .look import atmosphere
from .studio import ffmpeg_bin
from .warp import cover

OUT_SIZE = (1080, 1920)
REALISTIC = ROOT / "assets" / "ralle" / "realistic" / "08_Realistisch_Portrait.jpg"
CARTOON = ROOT / "assets" / "ralle" / "backgrounds" / "couch-scene.jpg"
OUT = ROOT / "output" / "ralle-welt-zeichentrick-uebergang-3s.mp4"


def transition_frame(real: Image.Image, cartoon: Image.Image, t: float,
                     size: tuple[int, int] = OUT_SIZE, seed: int = 7) -> Image.Image:
    """t=0 real, t=1 cartoon; a CRT-static band wipes between the plates."""
    a = cover(real.convert("RGB"), size, (0.5, 0.45))
    b = cover(cartoon.convert("RGB"), size, (0.5, 0.45))
    p = max(0.0, min(1.0, t))
    eased = p * p * (3 - 2 * p)
    mix = Image.blend(a, b, eased)
    band = np.clip(1.0 - abs(np.linspace(0, 1, size[1]) - eased) / 0.20, 0, 1)
    if band.max() > 0.01:
        noise = np.random.default_rng(seed).integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)
        noisy = Image.fromarray(noise).filter(ImageFilter.GaussianBlur(1.4)).convert("RGBA")
        mask = np.repeat((band * 145)[:, None], size[0], axis=1).astype(np.uint8)
        alpha = Image.fromarray(mask, "L").filter(ImageFilter.GaussianBlur(18))
        noisy.putalpha(alpha)
        mix = Image.alpha_composite(mix.convert("RGBA"), noisy)
    # One-frame chroma tear at the middle of the wipe.
    if 0.35 < p < 0.65:
        arr = np.asarray(mix).copy()
        arr[:, :, 0] = np.roll(arr[:, :, 0], 5, axis=0)
        mix = Image.fromarray(arr)
    return atmosphere(mix, p * 3.0, seed=seed + int(p * 100))


def render(output: Path = OUT) -> Path:
    import tempfile
    frames = Path(tempfile.mkdtemp(prefix="wf-transition-"))
    real = Image.open(REALISTIC).convert("RGB")
    cartoon = Image.open(CARTOON).convert("RGB")
    duration, fps = 3.0, FPS
    for i in range(int(duration * fps)):
        transition_frame(real, cartoon, i / (duration * fps - 1)).save(frames / f"f_{i:04d}.png")
    audio = ROOT / "productions" / "ralle-couch-episode-01" / "audio" / "scene.wav"
    cmd = [ffmpeg_bin(), "-y", "-nostdin", "-framerate", str(fps), "-i", str(frames / "f_%04d.png")]
    if audio.is_file():
        cmd += ["-ss", "0", "-t", str(duration), "-i", str(audio), "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "21",
            "-t", str(duration), "-movflags", "+faststart", str(output)]
    if not audio.is_file():
        cmd += ["-an"]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    return output


if __name__ == "__main__":
    print(render())
