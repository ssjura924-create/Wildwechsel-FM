#!/usr/bin/env python3
"""Assemble the publishable 9:16 short from existing Ralle material.

Timeline (hard cuts, no flashes, no morphing):
  intro -> original realistic scene -> startle -> drawn TV static ->
  cartoon surprise -> cartoon laugh -> outro

All source clips are existing files. The only generated element is the
already accepted LTX-2.3 startle shot from the previous production step.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "productions/film-v1"
PARTS = OUT / "parts"
FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1080, 1920, 24


def run(*args: str) -> None:
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def normal(src: Path, dst: Path, start: float = 0.0, duration: float | None = None) -> None:
    args = ["-ss", f"{start:.3f}", "-i", str(src)]
    if duration is not None:
        args += ["-t", f"{duration:.3f}"]
    args += [
        "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=decrease,"
        f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-af", "aresample=48000",
        "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(dst),
    ]
    run(*args)


def crop_vertical(src: Path, dst: Path, x: int, start: float = 0.0,
                  duration: float | None = None, width: int = 288) -> None:
    args = ["-ss", f"{start:.3f}", "-i", str(src)]
    if duration is not None:
        args += ["-t", f"{duration:.3f}"]
    args += [
        "-vf", f"crop={width}:512:{x}:0,scale=1080:1920,setsar=1,fps=24",
        "-af", "aresample=48000",
        "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(dst),
    ]
    run(*args)


def main(real_duration: float = 7.5,
         final_name: str = "wildwechsel-ralle-durch-die-mattscheibe-17s.mp4") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PARTS.mkdir(parents=True, exist_ok=True)
    intro = ROOT / "assets/intro/intro-9x16-v8-safe.mp4"
    original = ROOT / "01_Original_Master/Original_Ralle_Wohnzimmer.mp4"
    startle = ROOT / "productions/flow-free-ralle-startle/ralle-startle-2.1s.mp4"
    cartoon = ROOT / "output/wildwechsel-ralle-couch-episode-01-15s.mp4"
    outro = ROOT / "assets/intro/outro-9x16-v8-safe.mp4"

    normal(intro, PARTS / "00-intro.mp4")
    crop_vertical(original, PARTS / "01-real.mp4", 230, 0.0, real_duration)
    crop_vertical(startle, PARTS / "02-startle.mp4", 230)
    crop_vertical(startle, PARTS / "03-tv.mp4", 650, 1.8, 0.3, width=246)
    normal(cartoon, PARTS / "04-static.mp4", 11.30, 0.30)
    normal(cartoon, PARTS / "05-surprise.mp4", 9.35, 0.65)
    normal(cartoon, PARTS / "06-laugh.mp4", 10.00, 0.80)
    normal(outro, PARTS / "07-outro.mp4")

    order = ["00-intro.mp4", "01-real.mp4", "02-startle.mp4", "03-tv.mp4",
             "04-static.mp4", "05-surprise.mp4", "06-laugh.mp4", "07-outro.mp4"]
    concat_list = PARTS / "concat.txt"
    concat_list.write_text("".join(f"file '{PARTS / name}'\n" for name in order), encoding="utf-8")
    joined = OUT / "film-v1-joined.mp4"
    run("-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(joined))

    final = OUT / final_name
    run(
        "-i", str(joined),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-movflags", "+faststart",
        "-metadata", "title=Wildwechsel FM – Durch die Mattscheibe",
        "-metadata", "artist=Wildwechsel FM",
        "-metadata", "comment=Free production test; original Ralle assets only",
        str(final),
    )
    print(final)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--real-duration", type=float, default=7.5)
    parser.add_argument("--output", default="wildwechsel-ralle-durch-die-mattscheibe-17s.mp4")
    args = parser.parse_args()
    main(args.real_duration, args.output)
