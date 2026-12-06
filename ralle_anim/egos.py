"""Character bible for Ralle's approved alter egos.

The visual designs come from the locked sheet
``assets/ralle/source/05_Cartoon_Alter_Egos.jpg``. This module does not draw
new characters. It gives each approved panel a voice colour, a movement tempo
and a small acting recipe that the rig can perform.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import ROOT

PORTRAITS = ROOT / "productions" / "alter-egos"

# Local Piper + ffmpeg DSP. No cloud voice, no paid API.
VOICE_FREch = (
    "asetrate=22050*1.035,aresample=48000,atempo=1/1.035,"
    "highpass=f=82,lowpass=f=12000,"
    "equalizer=f=3500:t=q:w=1.0:g=1.9,"
    "acompressor=threshold=-18dB:ratio=3:attack=8:release=170,"
    "loudnorm=I=-16:TP=-1.5:LRA=9"
)
VOICE_WARM = (
    "asetrate=22050*0.96,aresample=48000,atempo=1/0.96,"
    "highpass=f=65,lowpass=f=9800,"
    "equalizer=f=165:t=q:w=1.2:g=1.6,"
    "equalizer=f=2900:t=q:w=1.2:g=-1.1,"
    "acompressor=threshold=-19dB:ratio=3:attack=8:release=190,"
    "loudnorm=I=-16:TP=-1.5:LRA=9"
)
VOICE_DRY = (
    "asetrate=22050*0.92,aresample=48000,atempo=1/0.92,"
    "highpass=f=72,lowpass=f=8200,"
    "equalizer=f=2450:t=q:w=1.5:g=1.1,"
    "acompressor=threshold=-21dB:ratio=4:attack=5:release=150,"
    "loudnorm=I=-16:TP=-1.5:LRA=8"
)
VOICE_DEEP = (
    "asetrate=22050*0.90,aresample=48000,atempo=1/0.90,"
    "highpass=f=58,lowpass=f=7600,"
    "equalizer=f=150:t=q:w=1.4:g=2.0,"
    "equalizer=f=3100:t=q:w=1.4:g=-1.4,"
    "acompressor=threshold=-20dB:ratio=4:attack=6:release=200,"
    "loudnorm=I=-16:TP=-1.5:LRA=8"
)


@dataclass(frozen=True)
class Ego:
    id: str
    name: str
    tagline: str
    voice_filter: str
    tempo: float
    head: str
    arm_left: float
    arm_right: float
    lean: float
    accent: tuple[int, int, int]
    portrait: Path


EGOS: dict[str, Ego] = {
    "klassisch": Ego(
        "klassisch", "Ralle", "Frech, direkt, herzlich", VOICE_FREch, 1.0,
        "smug", -10.0, 8.0, 0.0, (196, 38, 78), PORTRAITS / "ego-01-klassisch.jpg"),
    "forscher": Ego(
        "forscher", "Professor Ralle", "Wissenschaft mit Schnauzbart", VOICE_WARM, .86,
        "thinking", -26.0, -34.0, -2.5, (72, 96, 160), PORTRAITS / "ego-02-forscher.jpg"),
    "mechaniker": Ego(
        "mechaniker", "Schrauber-Ralle", "Kontaktprobleme sind Chefsache", VOICE_DRY, .94,
        "smug", -36.0, 34.0, 1.5, (196, 112, 38), PORTRAITS / "ego-03-mechaniker.jpg"),
    "detektiv": Ego(
        "detektiv", "Inspektor Ralle", "Jeder Fall hat eine Chipspur", VOICE_DEEP, .88,
        "sly", -20.0, 16.0, 5.0, (154, 112, 48), PORTRAITS / "ego-05-detektiv.jpg"),
    "disco": Ego(
        "disco", "Disco-Ralle", "Glitzer ist eine Haltung", VOICE_FREch, 1.12,
        "laugh", -16.0, -68.0, -2.0, (206, 52, 132), PORTRAITS / "ego-04-disco.jpg"),
    "stunt": Ego(
        "stunt", "Stunt-Ralle", "Sicherheitsgurt? Optional.", VOICE_FREch, 1.2,
        "surprised", -48.0, 46.0, -3.0, (126, 92, 64), PORTRAITS / "ego-06-stunt.jpg"),
}


def get_ego(name: str) -> Ego:
    return EGOS.get(name.lower(), EGOS["klassisch"])
