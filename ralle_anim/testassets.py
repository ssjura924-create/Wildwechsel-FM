"""Small non-dialogue audio bed used by the technical import test.

The generated voice channel is a warm formant test signal, not speech. It
exists only to verify that an imported voice track is mixed and that the
project has a real audio channel. Real productions must upload a recording.
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np


def _write_wav(path: Path, left: np.ndarray, right: np.ndarray, rate: int = 48000) -> None:
    left = np.clip(left, -0.98, 0.98)
    right = np.clip(right, -0.98, 0.98)
    data = np.empty((left.size, 2), dtype=np.int16)
    data[:, 0] = (left * 32767).astype(np.int16)
    data[:, 1] = (right * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(data.tobytes())


def make_test_audio(voice_path: Path, music_path: Path, duration: float = 8.0,
                    rate: int = 48000) -> None:
    voice_path.parent.mkdir(parents=True, exist_ok=True)
    music_path.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(duration * rate), dtype=np.float64) / rate

    # Non-verbal voice test: a soft hum with vowel-like formants and pauses.
    env = np.zeros_like(t)
    for start, end in ((0.6, 2.4), (3.0, 4.9), (5.5, 7.4)):
        mask = (t >= start) & (t <= end)
        local = (t[mask] - start) / max(0.001, end - start)
        env[mask] = np.sin(np.pi * local) ** 0.7
    f0 = 128.0 + 4.0 * np.sin(2 * np.pi * 0.35 * t)
    hum = (
        0.50 * np.sin(2 * np.pi * f0 * t)
        + 0.22 * np.sin(2 * np.pi * 2 * f0 * t)
        + 0.10 * np.sin(2 * np.pi * 3 * f0 * t)
        + 0.05 * np.sin(2 * np.pi * 5 * f0 * t)
    )
    voice = env * hum * 0.34
    voice += 0.006 * np.random.default_rng(17).normal(0, 1, t.size) * env
    _write_wav(voice_path, voice, np.roll(voice, 31), rate)

    # Slow 1980s chord pad, bass pulse and vinyl noise. No melody or speech.
    chords = [
        (110.00, 164.81, 220.00, 261.63),
        (98.00, 146.83, 196.00, 246.94),
        (130.81, 164.81, 196.00, 261.63),
        (87.31, 130.81, 174.61, 220.00),
    ]
    music = np.zeros_like(t)
    segment = duration / len(chords)
    for index, chord in enumerate(chords):
        start = index * segment
        local = t - start
        mask = (local >= 0) & (local < segment)
        fade = np.clip(local[mask] / 0.6, 0, 1) * np.clip((segment - local[mask]) / 0.8, 0, 1)
        for note in chord:
            music[mask] += fade * 0.055 * np.sin(2 * np.pi * note * local[mask])
            music[mask] += fade * 0.025 * np.sin(2 * np.pi * note * 2.003 * local[mask])
    bass = 0.10 * np.sin(2 * np.pi * 55 * t) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.25 * t) ** 2)
    vinyl = 0.008 * np.random.default_rng(3).normal(0, 1, t.size)
    music = (music + bass + vinyl) * 0.9
    _write_wav(music_path, music, np.roll(music, 97), rate)
