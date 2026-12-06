#!/usr/bin/env python3
"""Automatic German lip-sync for Ralle.

Pipeline:
  1. Synthesize each line with Piper (free, local).
  2. Measure the real line duration.
  3. Split the line into words, estimate word durations from German syllable
     weight, and reserve natural pauses for commas and sentence ends.
  4. Map German graphemes to the nine Ralle visemes.
  5. Write a viseme timeline, the joined voice track and an SRT.

The result is audio-timed: every viseme segment lies inside the measured
duration of its line. No paid API and no external aligner are required.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = ROOT / "models" / "voice.onnx"

WORD_RE = re.compile(r"[A-Za-zÄÖÜäöüß]+")
VOWEL_RE = re.compile(r"[aeiouyäöü]+")

# German grapheme -> viseme weights. Digraphs are checked first.
DIGRAPHS = [
    ("sch", [("I", 1.15)]),
    ("ch", [("I", 1.00)]),
    ("ph", [("F", 1.00)]),
    ("th", [("L", 0.90)]),
    ("ck", [("L", 0.90)]),
    ("pf", [("M", 0.50), ("F", 0.80)]),
    ("qu", [("U", 0.70), ("A", 0.60)]),
    ("ei", [("A", 0.80), ("I", 0.80)]),
    ("ai", [("A", 0.80), ("I", 0.80)]),
    ("eu", [("O", 0.80), ("I", 0.80)]),
    ("äu", [("O", 0.80), ("I", 0.80)]),
    ("au", [("A", 0.80), ("U", 0.80)]),
    ("ie", [("I", 1.20)]),
    ("aa", [("A", 1.20)]),
    ("ee", [("E", 1.20)]),
    ("oo", [("O", 1.20)]),
]

SINGLE = {
    "a": ("A", 1.00), "ä": ("A", 1.00),
    "e": ("E", 1.00),
    "i": ("I", 1.00), "y": ("I", 0.90),
    "o": ("O", 1.00),
    "u": ("U", 1.00), "ü": ("U", 1.00),
    "m": ("M", 0.60), "b": ("M", 0.60), "p": ("M", 0.60),
    "f": ("F", 0.70), "v": ("F", 0.70), "w": ("F", 0.70),
    "s": ("I", 0.60), "z": ("I", 0.60), "ß": ("I", 0.60),
    "l": ("L", 0.60), "n": ("L", 0.60), "d": ("L", 0.60),
    "t": ("L", 0.60), "r": ("L", 0.60), "k": ("L", 0.60),
    "g": ("L", 0.60), "h": ("L", 0.50), "c": ("L", 0.60),
    "x": ("L", 0.60), "j": ("I", 0.70),
}


def word_visemes(word: str) -> list[tuple[str, float]]:
    w = word.lower()
    out: list[tuple[str, float]] = []
    i = 0
    while i < len(w):
        matched = False
        for digraph, vis in DIGRAPHS:
            if w.startswith(digraph, i):
                out.extend(vis)
                i += len(digraph)
                matched = True
                break
        if matched:
            continue
        ch = w[i]
        vis, weight = SINGLE.get(ch, ("L", 0.45))
        out.append((vis, weight))
        i += 1
    if not out:
        out = [("L", 1.0)]
    merged: list[tuple[str, float]] = []
    for vis, weight in out:
        if merged and merged[-1][0] == vis:
            merged[-1] = (vis, merged[-1][1] + weight)
        else:
            merged.append((vis, weight))
    return merged


def syllable_weight(word: str) -> float:
    groups = VOWEL_RE.findall(word.lower())
    consonants = len(re.sub(r"[^a-zäöüß]", "", word.lower())) - sum(len(g) for g in groups)
    return max(1.0, float(len(groups))) + 0.10 * consonants


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def synth(text: str, out_wav: Path, model: Path = DEFAULT_MODEL,
          voice_filter: str | None = None) -> None:
    cmd = [sys.executable, "-m", "piper", "-m", str(model), "-f", str(out_wav), "--", text]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if voice_filter:
        raw = out_wav.with_name(out_wav.stem + "_raw.wav")
        out_wav.replace(raw)
        subprocess.run([_ffmpeg(), "-y", "-nostdin", "-loglevel", "error", "-i", str(raw),
                        "-af", voice_filter, "-ar", "48000", "-ac", "1",
                        "-c:a", "pcm_s16le", str(out_wav)], check=True)
        raw.unlink(missing_ok=True)


def _join_wavs(parts: list[Path], gaps: list[float], out_wav: Path) -> None:
    with wave.open(str(parts[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(out_wav), "wb") as out:
        out.setparams(params)
        for idx, part in enumerate(parts):
            with wave.open(str(part), "rb") as w:
                if w.getnchannels() != params.nchannels or w.getsampwidth() != params.sampwidth or w.getframerate() != params.framerate:
                    raise ValueError(f"WAV format mismatch in {part}")
                out.writeframes(w.readframes(w.getnframes()))
            if idx < len(gaps):
                gap = int(round(params.framerate * gaps[idx]))
                out.writeframes(b"\0" * gap * params.nchannels * params.sampwidth)


def _srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def _pause_after(word: str, next_token: str | None) -> float:
    if next_token in {",", ";", ":"}:
        return 0.15
    if next_token in {".", "!", "?"}:
        return 0.30
    return 0.035


def _prepend_pad(src: Path, dst: Path, intro: float, total: float) -> None:
    with wave.open(str(src), "rb") as w:
        params = w.getparams()
        frames = w.readframes(w.getnframes())
    with wave.open(str(dst), "wb") as out:
        out.setparams(params)
        out.writeframes(b"\0" * int(params.framerate * intro) * params.nchannels * params.sampwidth)
        out.writeframes(frames)
        current = intro + len(frames) / float(params.framerate * params.nchannels * params.sampwidth)
        if total > current:
            pad = int(params.framerate * (total - current))
            out.writeframes(b"\0" * pad * params.nchannels * params.sampwidth)


def build_timeline(lines: list[str], out_dir: Path,
                   model: Path = DEFAULT_MODEL, fps: int = 24,
                   line_gap: float = 0.26, intro: float = 0.0,
                   total: float | None = None,
                   voice_filters: list[str | None] | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    parts: list[Path] = []
    line_rows: list[dict] = []
    for i, line in enumerate(lines):
        wav = out_dir / f"line_{i:02d}.wav"
        synth(line, wav, model,
              voice_filters[i] if voice_filters and i < len(voice_filters) else None)
        parts.append(wav)
        line_rows.append({"text": line, "wav": str(wav), "duration": wav_duration(wav)})

    gaps = [line_gap] * (len(parts) - 1)
    voice = out_dir / "voice.wav"
    voice_raw = out_dir / "voice_raw.wav"
    _join_wavs(parts, gaps, voice_raw)

    visemes: list[dict] = []
    srt_rows: list[str] = []
    cursor = 0.0
    for idx, row in enumerate(line_rows):
        dur = float(row["duration"])
        start = cursor
        end = start + dur
        row["start"] = round(start, 3)
        row["end"] = round(end, 3)

        tokens = re.findall(r"[A-Za-zÄÖÜäöüß]+|[.,!?;:]", row["text"])
        words = [t for t in tokens if WORD_RE.fullmatch(t)]
        # pause after each word based on the punctuation that follows it
        pauses: list[float] = []
        for wi, w in enumerate(words):
            pos = tokens.index(w) if w in tokens else -1
            nxt = None
            if pos >= 0 and pos + 1 < len(tokens) and tokens[pos + 1] in {",", ";", ":", ".", "!", "?"}:
                nxt = tokens[pos + 1]
            pauses.append(_pause_after(w, nxt))
        total_pause = sum(pauses) + 0.08
        available = max(0.35, dur - total_pause)
        weights = [syllable_weight(w) for w in words]
        total_w = sum(weights) or 1.0

        t = start
        for wi, w in enumerate(words):
            wdur = available * weights[wi] / total_w
            vis = word_visemes(w)
            vtotal = sum(v[1] for v in vis) or 1.0
            vt = t
            for name, weight in vis:
                seg = wdur * weight / vtotal
                visemes.append({
                    "start": round(vt, 3),
                    "end": round(vt + seg, 3),
                    "viseme": name,
                })
                vt += seg
            t += wdur
            if pauses[wi] > 0.05:
                visemes.append({
                    "start": round(t, 3),
                    "end": round(t + pauses[wi], 3),
                    "viseme": "REST",
                })
            t += pauses[wi]
        if t < end:
            visemes.append({"start": round(t, 3), "end": round(end, 3), "viseme": "REST"})

        srt_rows.append(
            f"{idx+1}\n{_srt_time(start)} --> {_srt_time(end)}\n{row['text']}\n"
        )
        cursor = end + (line_gap if idx < len(line_rows) - 1 else 0.0)

    if intro:
        for row in line_rows:
            row["start"] = round(row["start"] + intro, 3)
            row["end"] = round(row["end"] + intro, 3)
        for seg in visemes:
            seg["start"] = round(seg["start"] + intro, 3)
            seg["end"] = round(seg["end"] + intro, 3)
        cursor += intro

    total_dur = total if total is not None else cursor + 0.15
    if intro > 0:
        visemes.append({"start": 0.0, "end": round(intro, 3), "viseme": "REST"})
    for i in range(len(line_rows) - 1):
        a, b = line_rows[i]["end"], line_rows[i + 1]["start"]
        if b > a:
            visemes.append({"start": a, "end": b, "viseme": "REST"})
    if total_dur > line_rows[-1]["end"]:
        visemes.append({"start": line_rows[-1]["end"], "end": round(total_dur, 3), "viseme": "REST"})
    visemes.sort(key=lambda x: x["start"])
    _prepend_pad(voice_raw, voice, intro, total_dur)
    srt_rows = [
        f"{i+1}\n{_srt_time(r['start'])} --> {_srt_time(r['end'])}\n{r['text']}\n"
        for i, r in enumerate(line_rows)
    ]
    data = {
        "fps": fps,
        "duration": round(total_dur, 3),
        "lines": [
            {"text": r["text"], "start": r["start"], "end": r["end"]}
            for r in line_rows
        ],
        "visemes": visemes,
    }
    (out_dir / "lipsync.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "subs.srt").write_text("\n".join(srt_rows), encoding="utf-8")
    return data


def viseme_at(timeline: dict, t: float) -> tuple[str, str, float]:
    """Return (current, next, blend) for smooth mouth interpolation."""
    segs = timeline["visemes"]
    if not segs:
        return "REST", "REST", 0.0
    if t < segs[0]["start"] or t >= segs[-1]["end"]:
        return "REST", "REST", 0.0
    for i, seg in enumerate(segs):
        if seg["start"] <= t < seg["end"]:
            nxt = segs[i + 1]["viseme"] if i + 1 < len(segs) else seg["viseme"]
            blend = (t - seg["start"]) / max(0.001, seg["end"] - seg["start"])
            # cross-fade only in the last 35% of a segment
            return seg["viseme"], nxt, max(0.0, (blend - 0.65) / 0.35)
    return segs[-1]["viseme"], segs[-1]["viseme"], 0.0


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="output/couch", type=Path)
    ap.add_argument("--model", default=str(DEFAULT_MODEL), type=Path)
    ap.add_argument("--intro", type=float, default=0.0)
    ap.add_argument("--total", type=float, default=None)
    ap.add_argument("lines", nargs="+", help="German lines")
    args = ap.parse_args()
    data = build_timeline(args.lines, args.out, args.model,
                          intro=args.intro, total=args.total)
    print(json.dumps(data["lines"], ensure_ascii=False, indent=2))
    print("duration:", data["duration"], "visemes:", len(data["visemes"]))
