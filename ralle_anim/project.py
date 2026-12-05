"""Production project description for the raster studio.

A project is deliberately explicit. It contains drawings, imported audio and
direction cues. The studio never writes dialogue and never invents a scene.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import ASSETS, FPS, MAX_DURATION, PRODUCTIONS, ROOT, ensure_dirs
from .errors import ProjectError

_REPO = ROOT


def _resolve(value: str | Path, base: Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    for candidate in (base / path, _REPO / path):
        if candidate.exists():
            return candidate
    return base / path


@dataclass
class Shot:
    start: float
    end: float
    camera: str = "wide"
    zoom_from: float = 1.0
    zoom_to: float = 1.0
    center: tuple[float, float] = (0.5, 0.55)
    angle: float = 0.0
    perspective: float = 0.0
    shake: float = 0.0

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "Shot":
        return cls(
            start=float(row.get("start", 0)),
            end=float(row.get("end", 0)),
            camera=str(row.get("camera", "wide")),
            zoom_from=float(row.get("zoom_from", 1.0)),
            zoom_to=float(row.get("zoom_to", row.get("zoom_from", 1.0))),
            center=tuple(row.get("center", (0.5, 0.55))),  # type: ignore[arg-type]
            angle=float(row.get("angle", 0)),
            perspective=float(row.get("perspective", 0)),
            shake=float(row.get("shake", 0)),
        )


@dataclass
class Gesture:
    time: float
    pose: str
    blend: float = 0.35

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "Gesture":
        return cls(float(row.get("time", 0)), str(row.get("pose", "idle")), float(row.get("blend", 0.35)))


@dataclass
class Expression:
    time: float
    name: str
    blend: float = 0.3

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "Expression":
        return cls(float(row.get("time", 0)), str(row.get("name", "neutral")), float(row.get("blend", 0.3)))


@dataclass
class Project:
    id: str
    title: str
    base: Path
    size: tuple[int, int] = (1080, 1920)
    fps: int = FPS
    duration: float = 8.0
    background: Path | None = None
    character_reference: Path | None = None
    poses: dict[str, Path] = field(default_factory=dict)
    expressions: dict[str, Path] = field(default_factory=dict)
    shots: list[Shot] = field(default_factory=list)
    gestures: list[Gesture] = field(default_factory=list)
    expression_cues: list[Expression] = field(default_factory=list)
    voice: Path | None = None
    music: Path | None = None
    voice_gain: float = 1.0
    music_gain: float = 0.28
    direction: str = ""
    notes: str = ""

    def path(self, value: str | Path | None) -> Path | None:
        if value is None:
            return None
        return _resolve(value, self.base)

    def validate(self) -> None:
        if not self.id or not re.fullmatch(r"[a-zA-Z0-9_.-]+", self.id):
            raise ProjectError("Project id may contain letters, numbers, dot, dash and underscore only.")
        if self.size[0] < 320 or self.size[1] < 320:
            raise ProjectError("Project resolution is too small.")
        if not 1.0 <= self.duration <= MAX_DURATION:
            raise ProjectError(f"Duration must be between 1 and {MAX_DURATION:.0f} seconds.")
        if self.background is None or not self.path(self.background).is_file():  # type: ignore[union-attr]
            raise ProjectError("A background image is required.")
        if self.character_reference is None or not self.path(self.character_reference).is_file():  # type: ignore[union-attr]
            raise ProjectError("An original character drawing is required. No substitute will be used.")
        for shot in self.shots:
            if shot.end <= shot.start:
                raise ProjectError(f"Shot ends before it starts: {shot.start}-{shot.end}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": 1,
            "id": self.id,
            "title": self.title,
            "size": list(self.size),
            "fps": self.fps,
            "duration": self.duration,
            "background": str(self.background) if self.background else None,
            "character": {
                "reference": str(self.character_reference) if self.character_reference else None,
                "poses": {k: str(v) for k, v in self.poses.items()},
                "expressions": {k: str(v) for k, v in self.expressions.items()},
            },
            "shots": [
                {
                    "start": s.start, "end": s.end, "camera": s.camera,
                    "zoom_from": s.zoom_from, "zoom_to": s.zoom_to,
                    "center": list(s.center), "angle": s.angle,
                    "perspective": s.perspective, "shake": s.shake,
                }
                for s in self.shots
            ],
            "gestures": [{"time": g.time, "pose": g.pose, "blend": g.blend} for g in self.gestures],
            "expressions": [{"time": e.time, "name": e.name, "blend": e.blend} for e in self.expression_cues],
            "audio": {
                "voice": str(self.voice) if self.voice else None,
                "music": str(self.music) if self.music else None,
                "voice_gain": self.voice_gain,
                "music_gain": self.music_gain,
            },
            "direction": self.direction,
            "notes": self.notes,
        }

    def save(self) -> Path:
        self.base.mkdir(parents=True, exist_ok=True)
        path = self.base / "project.json"
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return path


def load_project(project_or_dir: str | Path) -> Project:
    path = Path(project_or_dir)
    if path.is_dir():
        path = path / "project.json"
    if not path.is_file():
        raise ProjectError(f"Project not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    character = data.get("character", {})
    project = Project(
        id=str(data.get("id", base.name)),
        title=str(data.get("title", base.name)),
        base=base,
        size=tuple(data.get("size", (1080, 1920))),  # type: ignore[arg-type]
        fps=int(data.get("fps", FPS)),
        duration=float(data.get("duration", 8.0)),
        background=Path(data["background"]) if data.get("background") else None,
        character_reference=Path(character["reference"]) if character.get("reference") else None,
        poses={k: Path(v) for k, v in character.get("poses", {}).items()},
        expressions={k: Path(v) for k, v in character.get("expressions", {}).items()},
        shots=[Shot.from_dict(row) for row in data.get("shots", [])],
        gestures=[Gesture.from_dict(row) for row in data.get("gestures", [])],
        expression_cues=[Expression.from_dict(row) for row in data.get("expressions", [])],
        voice=Path(data["audio"]["voice"]) if data.get("audio", {}).get("voice") else None,
        music=Path(data["audio"]["music"]) if data.get("audio", {}).get("music") else None,
        voice_gain=float(data.get("audio", {}).get("voice_gain", 1.0)),
        music_gain=float(data.get("audio", {}).get("music_gain", 0.28)),
        direction=str(data.get("direction", "")),
        notes=str(data.get("notes", "")),
    )
    project.validate()
    return project


def list_projects() -> list[dict[str, Any]]:
    ensure_dirs()
    result = []
    for directory in sorted(PRODUCTIONS.iterdir()):
        path = directory / "project.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            result.append({
                "id": data.get("id", directory.name),
                "title": data.get("title", directory.name),
                "duration": data.get("duration"),
                "size": data.get("size"),
                "video": f"/media/{directory.name}/final.mp4",
            })
        except Exception:
            continue
    return result


def default_test_project(project_id: str = "import-test", duration: float = 15.0) -> Project:
    """Create an explicit technical test from the locked drawings.

    It imports a background, a voice test signal and a music bed. It contains
    no dialogue and no burned-in text.
    """
    from .testassets import make_test_audio

    ensure_dirs()
    base = PRODUCTIONS / project_id
    layers = base / "layers"
    audio = base / "audio"
    layers.mkdir(parents=True, exist_ok=True)
    audio.mkdir(parents=True, exist_ok=True)

    reference = ASSETS / "reference" / "ralle-front.png"
    if not reference.is_file():
        raise ProjectError("Original Ralle drawing is missing; refusing to build a substitute.")
    background_src = ASSETS / "backgrounds" / "night-skyline.png"
    if not background_src.is_file():
        raise ProjectError(f"Background missing: {background_src}")
    background = layers / "background.png"
    from PIL import Image
    image = Image.open(background_src).convert("RGB")
    # Remove the printed sheet header from the background; keep the artwork.
    image.crop((0, 78, image.width, image.height)).save(background)

    from .sheets import export_derived_assets
    derived = export_derived_assets(base / "derived")
    poses = {key.split(":", 1)[1]: path for key, path in derived.items() if key.startswith("pose:")}
    expressions = {key.split(":", 1)[1]: path for key, path in derived.items() if key.startswith("head:")}

    voice = audio / "voice-testsignal.wav"
    music = audio / "music-test.wav"
    make_test_audio(voice, music, duration=duration)

    d = float(duration)
    shots = [
        Shot(0.0, d * 0.27, "wide", 1.02, 1.10, (0.50, 0.54), 0.0, 0.0, 0.2),
        Shot(d * 0.27, d * 0.55, "medium", 1.20, 1.30, (0.50, 0.48), -1.5, 4.0, 0.3),
        Shot(d * 0.55, d * 0.78, "close", 1.62, 1.76, (0.50, 0.30), 3.0, 8.0, 0.4),
        Shot(d * 0.78, d, "wide", 1.22, 1.04, (0.50, 0.55), -2.0, -3.0, 0.2),
    ]
    project = Project(
        id=project_id,
        title=f"Ralle – technischer {int(d)}-Sekunden-Test (ohne Dialog)",
        base=base,
        size=(1080, 1920),
        fps=24,
        duration=d,
        background=background,
        character_reference=reference,
        poses=poses,
        expressions=expressions,
        shots=shots,
        gestures=[
            Gesture(0.0, "idle", 0.0),
            Gesture(d * 0.275, "wave", 0.45),
            Gesture(d * 0.555, "idle", 0.35),
            Gesture(d * 0.79, "point", 0.45),
        ],
        expression_cues=[
            Expression(0.0, "neutral", 0.0),
            Expression(d * 0.56, "surprised", 0.35),
            Expression(d * 0.68, "happy", 0.35),
            Expression(d * 0.80, "happy", 0.4),
        ],
        voice=voice,
        music=music,
        voice_gain=1.0,
        music_gain=0.30,
        direction=(
            "SHOT 0-4 wide\nSHOT 4-8 medium\nSHOT 8-12 close\n"
            "GESTURE 4 wave\nEXPRESSION 9 surprised\nSHOT 12-15 wide"
        ),
        notes="Technischer Import- und Animationstest. Kein Dialog, keine Untertitel.",
    )
    project.validate()
    project.save()
    return project
