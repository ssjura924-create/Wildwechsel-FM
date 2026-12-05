#!/usr/bin/env python3
"""Drei lokale deutsche Stimmproben für Ralle.

Es wird kein Dialog erfunden: Der Text ist eine neutrale technische
Stimmprobe und ausdrücklich als solche gekennzeichnet. Piper läuft lokal mit
dem CC0-Modell de_DE-thorsten-high; es gibt keine kostenpflichtige API.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "voice.onnx"
TEXT = ROOT / "inputs" / "ralle-voice-test.txt"
OUT = ROOT / "productions" / "voice-samples-v2"

VARIANTS = (
    {
        "id": "warm-rau",
        "name": "Warm & rau",
        "filter": (
            "asetrate=22050*0.96,aresample=48000,atempo=1/0.96,"
            "highpass=f=65,lowpass=f=9800,"
            "equalizer=f=165:t=q:w=1.2:g=1.6,"
            "equalizer=f=2900:t=q:w=1.2:g=-1.1,"
            "acompressor=threshold=-19dB:ratio=3:attack=8:release=190,"
            "loudnorm=I=-16:TP=-1.5:LRA=9"
        ),
    },
    {
        "id": "trocken-schnoddrig",
        "name": "Trocken & schnoddrig",
        "filter": (
            "asetrate=22050*0.92,aresample=48000,atempo=1/0.92,"
            "highpass=f=72,lowpass=f=8200,"
            "equalizer=f=2450:t=q:w=1.5:g=1.1,"
            "acompressor=threshold=-21dB:ratio=4:attack=5:release=150,"
            "loudnorm=I=-16:TP=-1.5:LRA=8"
        ),
    },
    {
        "id": "frech-hell",
        "name": "Frech & hell",
        "filter": (
            "asetrate=22050*1.035,aresample=48000,atempo=1/1.035,"
            "highpass=f=82,lowpass=f=12000,"
            "equalizer=f=3500:t=q:w=1.0:g=1.9,"
            "acompressor=threshold=-18dB:ratio=3:attack=8:release=170,"
            "loudnorm=I=-16:TP=-1.5:LRA=9"
        ),
    },
)


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError("\n".join(result.stderr.strip().splitlines()[-10:]))


def main() -> int:
    if not MODEL.is_file():
        raise SystemExit(f"Piper-Modell fehlt: {MODEL}")
    if not TEXT.is_file():
        raise SystemExit(f"Stimmproben-Text fehlt: {TEXT}")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg wird benötigt")
    lines = [line.strip() for line in TEXT.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        raise SystemExit("Stimmproben-Text ist leer")
    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / "voice-raw.wav"
    text = " ".join(lines)
    run([sys.executable, "-m", "piper", "-m", str(MODEL), "-f", str(raw), "--", text])
    rows = []
    for variant in VARIANTS:
        wav = OUT / f"ralle-stimme-{variant['id']}.wav"
        mp3 = OUT / f"ralle-stimme-{variant['id']}.mp3"
        run(["ffmpeg", "-y", "-i", str(raw), "-af", variant["filter"],
             "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
        run(["ffmpeg", "-y", "-i", str(wav), "-ar", "48000", "-ac", "1",
             "-c:a", "libmp3lame", "-b:a", "160k", str(mp3)])
        rows.append({"id": variant["id"], "name": variant["name"],
                     "wav": str(wav.relative_to(ROOT)), "mp3": str(mp3.relative_to(ROOT)),
                     "duration": round(wav_duration(wav), 3)})
    metadata = {
        "model": "de_DE-thorsten-high",
        "model_license": "CC0",
        "source_text": str(TEXT.relative_to(ROOT)),
        "text": lines,
        "kind": "technische Stimmprobe, kein Dialog",
        "variants": rows,
    }
    (OUT / "samples.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    (OUT / "README.md").write_text(
        "# Ralle – drei deutsche Stimmproben (v2)\n\n"
        "Lokal mit Piper und dem CC0-Modell `de_DE-thorsten-high` erzeugt. "
        "Der Text ist eine neutrale technische Stimmprobe, kein erfundener Dialog.\n\n"
        "| Datei | Charakter |\n|---|---|\n"
        "| `ralle-stimme-warm-rau.mp3` | warm, leicht rau, ruhiger |\n"
        "| `ralle-stimme-trocken-schnoddrig.mp3` | trocken, tiefer, schnoddrig |\n"
        "| `ralle-stimme-frech-hell.mp3` | heller, lebhafter, frech |\n\n"
        "Die MP3s sind zum Anhören, die WAVs für die Weiterverarbeitung. "
        "Keine kostenpflichtige API, kein Abonnement.\n",
        encoding="utf-8",
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
