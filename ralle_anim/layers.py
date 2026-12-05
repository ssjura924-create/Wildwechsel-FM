"""Layer-based puppet renderer for imported hand-drawn PNGs.

The renderer never draws a replacement character. It only composites the
artist's transparent PNG layers and moves those pixels. A project can use:

* one full ``base.png`` drawing plus optional ``pose-*.png`` keyframes, or
* a split rig with ``body.png``, ``head.png``, ``arm-left.png``,
  ``arm-right.png``, ``tail.png``, ``eyes-*.png`` and ``mouth-*.png``.

All layers are expected to share the same canvas. ``rig.json`` may override
z-order, pivot points, offsets, opacity and motion roles.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from PIL import Image, ImageEnhance, ImageFilter

from .errors import ProjectError
from .look import atmosphere
from .warp import camera_transform, cover, mesh_warp

CANONICAL = {
    "base", "body", "head", "arm-left", "arm-right", "tail",
    "eyes-open", "eyes-closed",
}
DEFAULT_Z = {
    "tail": -5, "body": 0, "base": 0, "arm-left": 5, "arm-right": 5,
    "head": 10, "eyes-open": 11, "eyes-closed": 11, "mouth-rest": 12,
}
MOUTH_ANCHOR = (0.56, 0.75)
MOUTH_WIDTH = 0.25
OPEN_MOUTHS = frozenset({"a", "e", "i", "o", "u"})
DEFAULT_PIVOT = {
    "head": (0.50, 0.90),
    "arm-left": (0.18, 0.38),
    "arm-right": (0.82, 0.38),
    "tail": (0.82, 0.55),
}


@dataclass
class Layer:
    name: str
    path: Path
    image: Image.Image
    z: int = 0
    pivot: tuple[float, float] = (0.5, 0.5)
    offset: tuple[int, int] = (0, 0)
    opacity: float = 1.0
    motion: str = "none"

    @property
    def size(self) -> tuple[int, int]:
        return self.image.size


def _stem(path: Path) -> str:
    return path.stem.lower().replace("_", "-")


def _canonical_name(stem: str) -> str | None:
    aliases = {
        "reference": "base", "character": "base", "torso": "body",
        "arm-l": "arm-left", "arm-r": "arm-right", "left-arm": "arm-left",
        "right-arm": "arm-right", "eye-open": "eyes-open", "eye-closed": "eyes-closed",
    }
    stem = aliases.get(stem, stem)
    if stem in CANONICAL or stem.startswith("mouth-"):
        return stem
    return None


def _translate(image: Image.Image, dx: float, dy: float) -> Image.Image:
    if abs(dx) < 0.01 and abs(dy) < 0.01:
        return image
    out = Image.new("RGBA", image.size)
    out.alpha_composite(image, (round(dx), round(dy)))
    return out


def _rotate(image: Image.Image, angle: float, pivot: tuple[float, float]) -> Image.Image:
    if abs(angle) < 0.01:
        return image
    px, py = pivot[0] * image.width, pivot[1] * image.height
    return image.rotate(angle, resample=Image.Resampling.BICUBIC, center=(px, py), expand=False)


def _crossfade(a: Image.Image, b: Image.Image, p: float,
               align: str = "bottom") -> Image.Image:
    p = max(0.0, min(1.0, p))
    p = p * p * (3.0 - 2.0 * p)
    size = (max(a.width, b.width), max(a.height, b.height))
    ca, cb = Image.new("RGBA", size), Image.new("RGBA", size)
    if align == "center":
        ca.alpha_composite(a, ((size[0] - a.width) // 2, (size[1] - a.height) // 2))
        cb.alpha_composite(b, ((size[0] - b.width) // 2, (size[1] - b.height) // 2))
    else:
        ca.alpha_composite(a, ((size[0] - a.width) // 2, size[1] - a.height))
        cb.alpha_composite(b, ((size[0] - b.width) // 2, size[1] - b.height))
    return Image.blend(ca, cb, p)


def _blink(t: float) -> bool:
    # A slow, deterministic blink; it never changes the character design.
    return (t % 3.7) < 0.11


@dataclass
class LayerRig:
    directory: Path
    canvas: tuple[int, int]
    layers: dict[str, Layer] = field(default_factory=dict)
    keyframes: dict[str, Layer] = field(default_factory=dict)
    heads: dict[str, Layer] = field(default_factory=dict)
    mouths: dict[str, Layer] = field(default_factory=dict)
    meta: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, directory: str | Path) -> "LayerRig":
        directory = Path(directory)
        if not directory.is_dir():
            raise ProjectError(f"Layer directory missing: {directory}")
        files: dict[str, Path] = {}
        for path in sorted(directory.glob("*.png")):
            files[_stem(path)] = path
        meta: dict[str, Any] = {}
        config = directory / "rig.json"
        if config.is_file():
            try:
                meta = json.loads(config.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise ProjectError(f"rig.json is not valid JSON: {exc}") from exc
        configured = meta.get("layers", {})
        layers: dict[str, Layer] = {}
        for stem, path in files.items():
            name = _canonical_name(stem)
            if not name:
                continue
            if name in layers:
                continue
            layers[name] = Layer(name=name, path=path, image=Image.open(path).convert("RGBA"))
        # A rig.json can add layers whose filenames are not canonical.
        if isinstance(configured, dict):
            for name, item in configured.items():
                if not isinstance(item, dict):
                    continue
                filename = str(item.get("file", f"{name}.png"))
                path = directory / filename
                if not path.is_file():
                    continue
                layer = Layer(name=name, path=path, image=Image.open(path).convert("RGBA"))
                layers[name] = layer
        keyframes: dict[str, Layer] = {}
        heads: dict[str, Layer] = {}
        mouths: dict[str, Layer] = {}
        for stem, path in files.items():
            if stem.startswith("pose-"):
                keyframes[stem[5:]] = Layer(stem[5:], path, Image.open(path).convert("RGBA"))
            elif stem.startswith("head-"):
                heads[stem[5:]] = Layer(stem[5:], path, Image.open(path).convert("RGBA"))
            elif stem.startswith("mouth-"):
                mouths[stem[6:]] = Layer(stem[6:], path, Image.open(path).convert("RGBA"))
        if not layers and not keyframes:
            raise ProjectError("No character PNG layers found. Add base.png or body.png.")
        sizes = [layer.image.size for layer in list(layers.values()) + list(keyframes.values())]
        canvas = tuple(meta.get("canvas", max(sizes, key=lambda size: size[0] * size[1])))
        rig = cls(directory, canvas, layers, keyframes, heads, mouths, meta)
        rig._apply_meta(configured)
        return rig

    def _apply_meta(self, configured: Any) -> None:
        if not isinstance(configured, dict):
            return
        for name, item in configured.items():
            layer = self.layers.get(name)
            if not layer or not isinstance(item, dict):
                continue
            layer.z = int(item.get("z", DEFAULT_Z.get(name, 0)))
            layer.pivot = tuple(item.get("pivot", DEFAULT_PIVOT.get(name, (0.5, 0.5))))  # type: ignore[assignment]
            layer.offset = tuple(item.get("offset", (0, 0)))  # type: ignore[assignment]
            layer.opacity = float(item.get("opacity", 1.0))
            layer.motion = str(item.get("motion", name))

    @property
    def base(self) -> Layer:
        layer = self.layers.get("body") or self.layers.get("base")
        if layer is None:
            raise ProjectError("The rig needs body.png or base.png. No substitute will be used.")
        return layer

    @property
    def split(self) -> bool:
        return "body" in self.layers

    def _head_at(self, project: Any, t: float) -> Layer | None:
        head = self.layers.get("head")
        if not head:
            return None
        cues = sorted(project.expression_cues, key=lambda cue: cue.time)
        if not cues or not self.heads:
            return head
        current, previous = cues[0], None
        for cue in cues:
            if cue.time <= t:
                previous, current = current, cue
            else:
                break
        target = self.heads.get(current.name, head)
        if previous and current.blend > 0:
            p = (t - current.time) / max(0.001, current.blend)
            if p < 1.0:
                old = self.heads.get(previous.name, head)
                target = Layer(target.name, target.path, _crossfade(old.image, target.image, p),
                               target.z, target.pivot, target.offset, target.opacity, target.motion)
        return target

    def _pose_at(self, project: Any, t: float) -> Image.Image | None:
        if not self.keyframes:
            return None
        cues = sorted(project.gestures, key=lambda cue: cue.time)
        if not cues:
            return (self.keyframes.get("idle") or self.base).image
        current, previous = cues[0], None
        for cue in cues:
            if cue.time <= t:
                previous, current = current, cue
            else:
                break
        image = (self.keyframes.get(current.pose) or self.keyframes.get("idle") or self.base).image
        if previous and current.blend > 0:
            p = (t - current.time) / max(0.001, current.blend)
            if p < 1.0:
                old = (self.keyframes.get(previous.pose) or self.keyframes.get("idle") or self.base).image
                image = _crossfade(old, image, p)
        return image

    def _expression_at(self, project: Any, t: float) -> Image.Image | None:
        if not self.heads:
            return None
        cues = sorted(project.expression_cues, key=lambda cue: cue.time)
        if not cues:
            return None
        current, previous = cues[0], None
        for cue in cues:
            if cue.time <= t:
                previous, current = current, cue
            else:
                break
        target = self.heads.get(current.name)
        if target is None:
            return None
        if previous and current.blend > 0:
            p = (t - current.time) / max(0.001, current.blend)
            old = self.heads.get(previous.name)
            if p < 1.0 and old is not None:
                # Head crops have slightly different transparent margins.
                # Center alignment keeps eyes and muzzle on top of each other.
                return _crossfade(old.image, target.image, p, align="center")
        return target.image

    def _mouth_at(self, project: Any, t: float) -> Image.Image | None:
        if not self.mouths:
            return None
        cues = sorted(getattr(project, "mouth_cues", []), key=lambda cue: cue.time)
        if not cues:
            return None
        current, previous = cues[0], None
        for cue in cues:
            if cue.time <= t:
                previous, current = current, cue
            else:
                break
        name = current.name.lower()
        # Closed/consonant shapes are drawn by the expression head. Only open
        # vowels are overlaid, so the approved mouth in the head stays intact.
        if name not in OPEN_MOUTHS:
            return None
        target = self.mouths.get(name)
        if target is None:
            return None
        if previous and current.blend > 0:
            prev_name = previous.name.lower()
            if prev_name in OPEN_MOUTHS:
                p = (t - current.time) / max(0.001, current.blend)
                old = self.mouths.get(prev_name)
                if p < 1.0 and old is not None:
                    return _crossfade(old.image, target.image, p)
        return target.image

    def _apply_mouth(self, head: Image.Image, project: Any, t: float) -> Image.Image:
        mouth = self._mouth_at(project, t)
        if mouth is None:
            return head
        anchor = tuple(self.meta.get("mouth_anchor", MOUTH_ANCHOR))
        width_frac = float(self.meta.get("mouth_width", MOUTH_WIDTH))
        width = max(1, round(head.width * width_frac))
        height = max(1, round(mouth.height * width / max(1, mouth.width)))
        mouth = mouth.resize((width, height), Image.Resampling.LANCZOS)
        out = head.copy()
        x = round(head.width * anchor[0]) - mouth.width // 2
        y = round(head.height * anchor[1]) - mouth.height // 2
        out.alpha_composite(mouth, (x, y))
        return out

    def _closeup(self, project: Any, t: float) -> Image.Image | None:
        head = self._expression_at(project, t)
        if head is None:
            return None
        base = self.base.image
        bbox = base.getbbox()
        if bbox is None:
            return None
        bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        torso = base.crop((bbox[0], bbox[1] + int(bh * 0.46), bbox[2], bbox[3]))
        target_w = max(1, round(bw * 0.94))
        head = head.copy()
        head = head.resize((target_w, max(1, round(head.height * target_w / max(1, head.width)))),
                           Image.Resampling.LANCZOS)
        head = self._apply_mouth(head, project, t)
        torso = torso.resize((max(1, round(target_w * 1.05)),
                              max(1, round(torso.height * target_w * 1.05 / max(1, torso.width)))),
                             Image.Resampling.LANCZOS)
        out = Image.new("RGBA", (max(head.width, torso.width), head.height + torso.height))
        out.alpha_composite(torso, ((out.width - torso.width) // 2, head.height - int(head.height * 0.10)))
        out.alpha_composite(head, ((out.width - head.width) // 2, 0))
        return out

    def render_native(self, project: Any, t: float, close: bool = False) -> Image.Image:
        if close:
            closeup = self._closeup(project, t)
            if closeup is not None:
                return closeup
        phase = t * 2.1
        breath = math.sin(phase * 1.15)
        sway = 0.006 * math.sin(phase * 0.47)
        pose = self._pose_at(project, t)
        if pose is not None:
            image = pose
            if image.size != self.canvas:
                image = _fit_canvas(image, self.canvas)
            image = mesh_warp(image, cols=12, rows=16, amplitude=0.007,
                              phase=phase, breath=breath, lean=sway)
            return _translate(image, sway * self.canvas[0], 0.003 * self.canvas[1] * breath)

        canvas = Image.new("RGBA", self.canvas)
        ordered = sorted(self.layers.values(), key=lambda layer: layer.z)
        head = self._head_at(project, t)
        for layer in ordered:
            if layer.name == "head":
                if head is None:
                    continue
                image = _rotate(head.image, 0.9 * math.sin(phase * 0.78), head.pivot)
                image = _translate(image, head.offset[0] + sway * self.canvas[0],
                                   head.offset[1] + 0.002 * self.canvas[1] * breath)
                canvas.alpha_composite(image)
                continue
            if layer.name in {"eyes-open", "eyes-closed"}:
                if layer.name == "eyes-closed" and not _blink(t):
                    continue
                if layer.name == "eyes-open" and _blink(t) and "eyes-closed" in self.layers:
                    continue
            image = layer.image
            if layer.name in {"base", "body"}:
                image = mesh_warp(image, cols=12, rows=16, amplitude=0.006,
                                  phase=phase, breath=breath, lean=sway)
            elif layer.name.startswith("mouth-"):
                if not _mouth_visible(project, t, layer.name[6:]):
                    continue
            elif layer.motion in {"arm-left", "arm-right"} or layer.name in {"arm-left", "arm-right"}:
                direction = -1.0 if layer.name == "arm-left" else 1.0
                angle = direction * (1.8 + 1.3 * math.sin(phase * 1.25 + direction))
                image = _rotate(image, angle, layer.pivot)
            elif layer.motion == "tail" or layer.name == "tail":
                image = _rotate(image, 4.5 * math.sin(phase * 0.72), layer.pivot)
            image = _translate(image, layer.offset[0] + sway * self.canvas[0],
                               layer.offset[1] + 0.003 * self.canvas[1] * breath)
            if layer.opacity < 1.0:
                image = image.copy()
                image.putalpha(image.getchannel("A").point(lambda v: int(v * layer.opacity)))
            canvas.alpha_composite(image)
        return canvas


def _fit_canvas(image: Image.Image, canvas: tuple[int, int]) -> Image.Image:
    out = Image.new("RGBA", canvas)
    bbox = image.getbbox()
    if bbox:
        image = image.crop(bbox)
    out.alpha_composite(image, ((canvas[0] - image.width) // 2, canvas[1] - image.height))
    return out


def _mouth_visible(project: Any, t: float, name: str) -> bool:
    cues = getattr(project, "mouth_cues", [])
    if not cues:
        return name == "rest"
    current = cues[0]
    for cue in sorted(cues, key=lambda cue: cue.time):
        if cue.time <= t:
            current = cue
        else:
            break
    return current.name.lower() == name


@lru_cache(maxsize=8)
def _rig_for(directory: str) -> LayerRig:
    return LayerRig.load(directory)


@lru_cache(maxsize=64)
def _load(path: str) -> Image.Image:
    return Image.open(path).convert("RGBA")


@lru_cache(maxsize=8)
def _background(path: str, world: tuple[int, int], close: bool) -> Image.Image:
    image = cover(_load(path), world, (0.5, 0.55))
    if close:
        image = image.filter(ImageFilter.GaussianBlur(3.0))
        image = ImageEnhance.Brightness(image).enhance(0.62)
    else:
        image = image.filter(ImageFilter.GaussianBlur(0.7))
        image = ImageEnhance.Brightness(image).enhance(0.84)
    overlay = Image.new("RGBA", world, (24, 18, 44, 20))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def _shot_at(project: Any, t: float) -> Any:
    if not project.shots:
        from .project import Shot
        return Shot(0.0, project.duration, "wide", 1.0, 1.04, (0.5, 0.55), 0.0, 0.0, 0.12)
    for shot in project.shots:
        if shot.start <= t < shot.end:
            return shot
    return project.shots[-1]


def _smooth(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _fit_height(image: Image.Image, height: int) -> Image.Image:
    bbox = image.getbbox()
    if bbox:
        image = image.crop(bbox)
    scale = height / max(1, image.height)
    return image.resize((max(1, round(image.width * scale)), max(1, height)),
                        Image.Resampling.LANCZOS)


def render_layer_frame(project: Any, t: float) -> Image.Image:
    shot = _shot_at(project, t)
    span = max(0.001, shot.end - shot.start)
    p = max(0.0, min(1.0, (t - shot.start) / span))
    zoom = _lerp(shot.zoom_from, shot.zoom_to, p)
    center = shot.center
    close = shot.camera in {"close", "closeup", "face"} or zoom >= 1.55
    margin = 1.62
    world = (max(project.size[0] + 2, round(project.size[0] * margin)),
             max(project.size[1] + 2, round(project.size[1] * margin)))
    bg = _background(str(project.path(project.background)), world, close)
    rig = _rig_for(str(project.layer_dir))
    character = rig.render_native(project, t, close=close)
    character = _fit_height(character, int(world[1] * 0.70))
    layer = Image.new("RGBA", world)
    x = (world[0] - character.width) // 2
    y = int(world[1] * 0.91) - character.height
    layer.alpha_composite(character, (x, y))
    composed = Image.alpha_composite(bg.copy(), layer)
    if shot.shake:
        dx = shot.shake * 0.0025 * world[0] * math.sin(t * 7.1 + 0.7)
        dy = shot.shake * 0.0018 * world[1] * math.sin(t * 5.3 + 1.9)
        center = (center[0] + dx / world[0], center[1] + dy / world[1])
    out = camera_transform(composed, project.size, zoom, center, shot.angle, shot.perspective)
    return atmosphere(out, t, seed=round(t * 1000) + 29)
