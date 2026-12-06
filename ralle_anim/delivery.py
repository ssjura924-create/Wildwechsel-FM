"""Delivery helpers for the local Wildwechsel FM studio.

The module only wraps existing renders with the approved series intro and
outro. It does not create new footage or publish anything automatically.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from .config import ROOT

INTRO = ROOT / "assets" / "intro" / "intro-9x16-v8-safe.mp4"
OUTRO = ROOT / "assets" / "intro" / "outro-9x16-v8-safe.mp4"


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def branded_cut(master: str | Path, output: str | Path,
                intro: str | Path = INTRO, outro: str | Path = OUTRO) -> Path:
    """Concatenate intro + master + outro into one 9:16 MP4.

    All three inputs must share the delivery format (1080x1920, 24 fps,
    48 kHz stereo). The approved bumpers already do; the function refuses to
    silently letterbox a mismatched master.
    """
    master, output = Path(master), Path(output)
    for path in (master, Path(intro), Path(outro)):
        if not path.is_file():
            raise FileNotFoundError(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        _ffmpeg(), "-y", "-nostdin", "-loglevel", "error",
        "-i", str(intro), "-i", str(master), "-i", str(outro),
        "-filter_complex",
        "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", str(output),
    ]
    subprocess.run(cmd, check=True)
    return output


def main() -> None:
    ap = argparse.ArgumentParser(description="Wrap a Ralle master with the approved intro/outro")
    ap.add_argument("master", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    print(branded_cut(args.master, args.output))


if __name__ == "__main__":
    main()
