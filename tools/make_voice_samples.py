#!/usr/bin/env python3
"""Create three free German voice samples from the approved narration.

The text is read verbatim from ``inputs/ralle-test-narration.txt``. Piper's
``de_DE-thorsten-high`` model is CC0 and runs locally. No paid API is used.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.lipsync_de import build_timeline  # noqa: E402

MODEL = ROOT / "models" / "voice.onnx"
TEXT = ROOT / "inputs" / "ralle-test-narration.txt"
OUT = ROOT / "productions" / "voice-samples"

VARIANTS = [
    {
        "id": "sample-1-warm",
        "name": "Warm & rau",
        "filter": (
            "asetrate=22050*0.96,aresample=48000,atempo=1/0.96,"
            "highpass=f=65,lowpass=f=10000,"
            "equalizer=f=170:t=q:w=1.2:g=1.5,"
            "equalizer=f=3000:t=q:w=1.2:g=-1.2,"
            "acompressor=threshold=-18dB:ratio=3:attack=8:release=180,"
            "loudnorm=I=-16:TP=-1.5:LRA=9"
        ),
    },
    {
        "id": "sample-2-schnoddrig",
        "name": "Trocken & schnoddrig",
        "filter": (
            "asetrate=22050*0.92,aresample=48000,atempo=1/0.92,"
            "highpass=f=75,lowpass=f=8200,"
            "equalizer=f=2500:t=q:w=1.4:g=1.0,"
            "acompressor=threshold=-20dB:ratio=4:attack=5:release=150,"
            "loudnorm=I=-16:TP=-1.5:LRA=8"
        ),
    },
    {
        "id": "sample-3-frech",
        "name": "Hell & frech",
        "filter": (
            "asetrate=22050*1.035,aresample=48000,atempo=1/1.035,"
            "highpass=f=80,lowpass=f=12000,"
            "equalizer=f=3500:t=q:w=1.0:g=1.8,"
            "acompressor=threshold=-18dB:ratio=3:attack=8:release=180,"
            "loudnorm=I=-16:TP=-1.5:LRA=9"
        ),
    },
]


def main() -> int:
    if not MODEL.is_file():
        raise SystemExit(f"Voice model missing: {MODEL}\nSee docs/voice-samples.md")
    if not TEXT.is_file():
        raise SystemExit(f"Approved narration missing: {TEXT}")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required")

    lines = [line.strip() for line in TEXT.read_text(encoding="utf-8").splitlines() if line.strip()]
    OUT.mkdir(parents=True, exist_ok=True)
    timeline_dir = OUT / "timeline"
    data = build_timeline(lines, timeline_dir, model=MODEL, fps=24, total=15.0)
    base = timeline_dir / "voice.wav"
    shutil.copy2(base, OUT / "voice-base.wav")

    rows = []
    for variant in VARIANTS:
        mp3 = OUT / f"{variant['id']}.mp3"
        wav = OUT / f"{variant['id']}.wav"
        cmd = [
            "ffmpeg", "-y", "-i", str(base), "-af", variant["filter"],
            "-ar", "48000", "-ac", "1", "-t", "15.000",
            "-c:a", "pcm_s16le", str(wav),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        cmd = [
            "ffmpeg", "-y", "-i", str(wav), "-ar", "48000", "-ac", "1",
            "-c:a", "libmp3lame", "-b:a", "128k", str(mp3),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        rows.append({"id": variant["id"], "name": variant["name"], "wav": str(wav), "mp3": str(mp3)})

    metadata = {
        "model": "de_DE-thorsten-high",
        "model_license": "CC0",
        "source_text": str(TEXT),
        "text": lines,
        "duration": data["duration"],
        "visemes": len(data["visemes"]),
        "variants": rows,
        "note": "Drei Klangvarianten derselben freigegebenen Textzeilen; keine neuen Dialoge.",
    }
    (OUT / "samples.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "README.md").write_text(
        "# Ralle – drei deutsche Stimmproben\n\n"
        "Lokal mit Piper und dem CC0-Modell `de_DE-thorsten-high` erzeugt.\n"
        "Der Text stammt unverändert aus `inputs/ralle-test-narration.txt`.\n\n"
        "| Datei | Charakter |\n|---|---|\n"
        "| `sample-1-warm.mp3` | warm, leicht rau, ruhig |\n"
        "| `sample-2-schnoddrig.mp3` | trocken, tiefer, schnoddrig |\n"
        "| `sample-3-frech.mp3` | heller, lebhafter, frech |\n\n"
        "Die WAV-Dateien sind für die Weiterverarbeitung, die MP3s zum Anhören.\n"
        "Keine kostenpflichtige API. Keine eingebrannten Untertitel.\n",
        encoding="utf-8",
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
