"""Branded and platform exports for the approved couch short.

Everything runs locally with FFmpeg. The module only re-encodes the finished
scene and appends the existing 9:16 intro/outro; it never redraws Ralle.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from .config import ROOT

OUT = ROOT / "output"
MAIN = OUT / "wildwechsel-ralle-couch-episode-01-15s.mp4"
BRANDED = OUT / "wildwechsel-ralle-couch-episode-01-branded-20s.mp4"
INTRO = ROOT / "assets" / "intro" / "intro-9x16-v7.mp4"
OUTRO = ROOT / "assets" / "intro" / "outro-9x16-v7.mp4"


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if not path:
        raise RuntimeError("ffmpeg fehlt")
    return path


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError("\n".join(result.stderr.strip().splitlines()[-15:]))


def _probe(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_name,width,height,r_frame_rate,sample_rate,channels",
         "-of", "json", str(path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])
    return json.loads(result.stdout)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assemble_branded(main: Path = MAIN, output: Path = BRANDED) -> Path:
    """Append the existing reusable 9:16 intro and outro to the 15 s scene."""
    for path in (main, INTRO, OUTRO):
        if not path.is_file():
            raise FileNotFoundError(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    template = (
        "[{i}:v]fps=24,scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}];"
        "[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]"
    )
    filters = [template.format(i=i) for i in range(3)]
    filters.append("[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
    _run([
        _ffmpeg(), "-y", "-i", str(INTRO), "-i", str(main), "-i", str(OUTRO),
        "-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
        "-crf", "22", "-maxrate", "14M", "-bufsize", "24M",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(output),
    ])
    return output


PROFILES = {
    "tiktok": {
        "label": "TikTok / Reels / Shorts",
        "crf": "23",
        "maxrate": "10M",
        "bufsize": "18M",
        "audio": "160k",
    },
    "youtube": {
        "label": "YouTube Shorts",
        "crf": "20",
        "maxrate": "16M",
        "bufsize": "28M",
        "audio": "192k",
    },
}


def export_platform(main: Path = MAIN, platform: str = "tiktok",
                    output: Path | None = None) -> Path:
    if platform not in PROFILES:
        raise ValueError(f"Unknown platform: {platform}")
    if not main.is_file():
        raise FileNotFoundError(main)
    profile = PROFILES[platform]
    output = output or OUT / f"wildwechsel-ralle-couch-episode-01-{platform}.mp4"
    _run([
        _ffmpeg(), "-y", "-i", str(main),
        "-vf", "fps=24,scale=1080:1920:force_original_aspect_ratio=decrease,"
               "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
        "-crf", profile["crf"], "-maxrate", profile["maxrate"], "-bufsize", profile["bufsize"],
        "-c:a", "aac", "-b:a", profile["audio"], "-ar", "48000", "-ac", "2",
        "-t", "15.000", "-movflags", "+faststart", str(output),
    ])
    return output


def export_all(main: Path = MAIN, output_dir: Path = OUT) -> dict:
    if not main.is_file():
        raise FileNotFoundError(main)
    output_dir.mkdir(parents=True, exist_ok=True)
    branded = assemble_branded(main, output_dir / BRANDED.name)
    tiktok = export_platform(main, "tiktok", output_dir / f"wildwechsel-ralle-couch-episode-01-tiktok.mp4")
    youtube = export_platform(main, "youtube", output_dir / f"wildwechsel-ralle-couch-episode-01-youtube.mp4")
    rows = {}
    for name, path in (("main", main), ("branded", branded), ("tiktok", tiktok), ("youtube", youtube)):
        info = _probe(path)
        rows[name] = {
            "file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "sha256": _sha256(path),
            "duration": float(info["format"]["duration"]),
            "size": int(info["format"]["size"]),
            "streams": info.get("streams", []),
        }
    payload = {
        "id": "ralle-couch-episode-01-exports",
        "intro": str(INTRO.relative_to(ROOT)),
        "outro": str(OUTRO.relative_to(ROOT)),
        "profiles": PROFILES,
        "outputs": rows,
        "note": "Lokale FFmpeg-Exporte; keine Veröffentlichung.",
    }
    (output_dir / "ralle-couch-episode-01-exports.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", type=Path, default=MAIN)
    parser.add_argument("--branded", action="store_true")
    parser.add_argument("--profiles", action="store_true")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    if args.all:
        print(json.dumps(export_all(args.main), ensure_ascii=False, indent=2))
    elif args.branded:
        print(assemble_branded(args.main))
    elif args.profiles:
        print(export_platform(args.main, "tiktok"))
        print(export_platform(args.main, "youtube"))
    else:
        parser.print_help()
