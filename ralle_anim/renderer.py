"""Raster compositing, camera movement and atmosphere for Ralle scenes."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from .errors import ProjectError
from .project import Project, Shot, load_project
from .warp import camera_transform, cover, mesh_warp


def _smooth(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


@lru_cache(maxsize=64)
def _load(path: str) -> Image.Image:
    image = Image.open(path)
    return image.convert("RGBA")


def _image(path: Path | str | None) -> Image.Image | None:
    if not path:
        return None
    p = Path(path)
    if not p.is_file():
        return None
    return _load(str(p))


def _fit_height(image: Image.Image, height: int) -> Image.Image:
    bbox = image.getbbox()
    if bbox:
        image = image.crop(bbox)
    scale = height / max(1, image.height)
    return image.resize((max(1, round(image.width * scale)), max(1, height)), Image.Resampling.LANCZOS)


def _shot_at(project: Project, t: float) -> Shot:
    if not project.shots:
        return Shot(0.0, project.duration, "wide", 1.0, 1.04, (0.5, 0.55), 0.0, 0.0, 0.12)
    for shot in project.shots:
        if shot.start <= t < shot.end:
            return shot
    return project.shots[-1]


def _shot_state(shot: Shot, t: float) -> tuple[float, tuple[float, float], float, float, float]:
    span = max(0.001, shot.end - shot.start)
    p = max(0.0, min(1.0, (t - shot.start) / span))
    return (
        _lerp(shot.zoom_from, shot.zoom_to, p),
        (shot.center[0], shot.center[1]),
        shot.angle,
        shot.perspective,
        shot.shake,
    )


def _pose_at(project: Project, t: float) -> tuple[Image.Image, str]:
    cues = sorted(project.gestures, key=lambda g: g.time)
    if not cues:
        image = _image(project.path(project.poses.get("idle"))) or _image(project.path(project.character_reference))
        if image is None:
            raise ProjectError("Original character drawing missing. No substitute will be used.")
        return image, "idle"
    current = cues[0]
    previous = None
    for cue in cues:
        if cue.time <= t:
            previous, current = current, cue
        else:
            break
    if previous is not None:
        p = max(0.0, min(1.0, (t - current.time) / max(0.001, current.blend)))
        if p < 1.0:
            a = _image(project.path(project.poses.get(previous.pose))) or _image(project.path(project.character_reference))
            b = _image(project.path(project.poses.get(current.pose))) or _image(project.path(project.character_reference))
            if a is not None and b is not None:
                return _crossfade(a, b, p), current.pose
    image = _image(project.path(project.poses.get(current.pose))) or _image(project.path(project.character_reference))
    if image is None:
        raise ProjectError(f"Pose drawing missing: {current.pose}. No substitute will be used.")
    return image, current.pose


def _crossfade(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    a = a.convert("RGBA")
    b = b.convert("RGBA")
    if a.size != b.size:
        b = b.resize(a.size, Image.Resampling.LANCZOS)
    # Align both drawings by their visible bottom centre.
    size = (max(a.width, b.width), max(a.height, b.height))
    canvas_a = Image.new("RGBA", size)
    canvas_b = Image.new("RGBA", size)
    canvas_a.alpha_composite(a, ((size[0] - a.width) // 2, size[1] - a.height))
    canvas_b.alpha_composite(b, ((size[0] - b.width) // 2, size[1] - b.height))
    out = Image.blend(canvas_a, canvas_b, _smooth(p))
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


def _expression_at(project: Project, t: float) -> tuple[Image.Image | None, str]:
    cues = sorted(project.expression_cues, key=lambda e: e.time)
    if not cues:
        return None, "neutral"
    current = cues[0]
    previous = None
    for cue in cues:
        if cue.time <= t:
            previous, current = current, cue
        else:
            break
    images = project.expressions
    if previous is not None:
        p = max(0.0, min(1.0, (t - current.time) / max(0.001, current.blend)))
        if p < 1.0:
            a = _image(project.path(images.get(previous.name)))
            b = _image(project.path(images.get(current.name)))
            if a is not None and b is not None:
                return _crossfade(a, b, p), current.name
    return _image(project.path(images.get(current.name))), current.name


def _character_height(world: tuple[int, int]) -> int:
    return int(world[1] * 0.82)


def _character_frame(project: Project, t: float, world: tuple[int, int],
                     close: bool, zoom: float, center: tuple[float, float]) -> Image.Image:
    ww, wh = world
    if close:
        head, _ = _expression_at(project, t)
        if head is None:
            head = _image(project.path(project.character_reference))
        if head is None:
            raise ProjectError("Expression drawing missing and no original reference available.")
        target_h = int(wh * 0.36)
        head = _fit_height(head, target_h)
        phase = t * 1.8
        head = mesh_warp(head, cols=8, rows=10, amplitude=0.006, phase=phase, breath=0.25)
        layer = Image.new("RGBA", world)
        x = (ww - head.width) // 2
        y = int(wh * 0.10) + int(4 * math.sin(phase * 1.3))
        # A close-up needs shoulders, otherwise the head floats. Use the
        # original reference body, never a generated substitute.
        body = _image(project.path(project.character_reference))
        if body is not None:
            bbox = body.getbbox()
            if bbox:
                body = body.crop(bbox)
            neck = int(body.height * 0.36)
            torso = body.crop((0, neck, body.width, body.height))
            width = int(head.width * 1.06)
            torso = torso.resize((width, max(1, round(torso.height * width / max(1, torso.width)))),
                                 Image.Resampling.LANCZOS)
            ty = y + head.height - int(head.height * 0.16)
            layer.alpha_composite(torso, ((ww - torso.width) // 2, ty))
        layer.alpha_composite(head, (x, y))
        return layer

    pose, _ = _pose_at(project, t)
    image = _fit_height(pose, int(world[1] * 0.66))
    phase = t * 2.05
    breath = math.sin(phase * 1.15)
    image = mesh_warp(image, cols=10, rows=14, amplitude=0.010, phase=phase,
                      breath=breath, lean=0.006 * math.sin(phase * 0.47))
    layer = Image.new("RGBA", world)
    visible_bottom = min(0.97, center[1] + 0.5 / max(1.0, zoom))
    x = (ww - image.width) // 2 + int(ww * 0.006 * math.sin(phase * 0.33))
    y = int(wh * (visible_bottom - 0.012)) - image.height
    # A soft contact shadow made from the drawing's own alpha; no geometric figure.
    alpha = image.getchannel("A").filter(ImageFilter.GaussianBlur(max(4, ww // 160)))
    shadow = Image.new("RGBA", image.size, (8, 7, 12, 0))
    shadow.putalpha(alpha.point(lambda v: int(v * 0.34)))
    shadow = shadow.resize((max(1, image.width + ww // 30), max(1, image.height // 8)), Image.Resampling.LANCZOS)
    layer.alpha_composite(shadow, ((ww - shadow.width) // 2, int(wh * (visible_bottom - 0.025))))
    layer.alpha_composite(image, (x, y))
    return layer


def _atmosphere(image: Image.Image, t: float, seed: int) -> Image.Image:
    arr = np.asarray(image.convert("RGB")).astype(np.float32)
    h, w = arr.shape[:2]
    # Warm highlights, cool shadows, slightly lifted blacks: late-80s film.
    arr = arr * np.array([1.035, 0.995, 0.945], dtype=np.float32)
    arr = np.clip(arr * 0.96 + 9.0, 0, 255)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2
    ny = (yy / h - 0.5) * 2
    vignette = np.clip(1.0 - 0.38 * (nx * nx + ny * ny) ** 0.72, 0.35, 1.0)
    arr *= vignette[:, :, None]
    # A soft amber light leak from the upper right.
    leak = np.clip(1.0 - ((xx / w - 0.92) ** 2 + (yy / h - 0.05) ** 2) ** 0.5 / 0.65, 0, 1) ** 2
    arr += leak[:, :, None] * np.array([42, 17, 2], dtype=np.float32)
    # Fine grain, deterministic per frame.
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 5.2, (h, w, 1)).astype(np.float32)
    arr += grain
    # Faint horizontal telecine lines.
    arr[::3, :, :] *= 0.993
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


@lru_cache(maxsize=8)
def _background_base(path: str, world: tuple[int, int], close: bool) -> Image.Image:
    bg = _load(path)
    frame = cover(bg, world, (0.5, 0.55))
    if close:
        frame = frame.filter(ImageFilter.GaussianBlur(3.0))
        frame = ImageEnhance.Brightness(frame).enhance(0.62)
    else:
        frame = frame.filter(ImageFilter.GaussianBlur(0.7))
        frame = ImageEnhance.Brightness(frame).enhance(0.84)
    overlay = Image.new("RGBA", world, (24, 18, 44, 20))
    return Image.alpha_composite(frame.convert("RGBA"), overlay)


def _background_frame(project: Project, t: float, world: tuple[int, int], close: bool) -> Image.Image:
    bg = _image(project.path(project.background))
    if bg is None:
        raise ProjectError("Background image missing.")
    return _background_base(str(project.path(project.background)), world, close).copy()


def render_frame(project: Project, t: float) -> Image.Image:
    shot = _shot_at(project, t)
    zoom, center, angle, perspective, shake = _shot_state(shot, t)
    close = shot.camera in {"close", "closeup", "face"} or zoom >= 1.55
    margin = 1.62
    world = (max(project.size[0] + 2, round(project.size[0] * margin)),
             max(project.size[1] + 2, round(project.size[1] * margin)))
    bg = _background_frame(project, t, world, close)
    char = _character_frame(project, t, world, close, zoom, center)
    composed = Image.alpha_composite(bg, char)
    # Handheld micro-movement; the camera itself remains a deliberate choice.
    if shake:
        dx = shake * 0.0025 * world[0] * math.sin(t * 7.1 + 0.7)
        dy = shake * 0.0018 * world[1] * math.sin(t * 5.3 + 1.9)
        center = (center[0] + dx / world[0], center[1] + dy / world[1])
    out = camera_transform(composed, project.size, zoom, center, angle, perspective)
    return _atmosphere(out, t, seed=round(t * 1000) + 13)


def render_preview(project_or_path: Project | str | Path, t: float, output: str | Path) -> Path:
    output = Path(output)
    project = project_or_path if isinstance(project_or_path, Project) else load_project(project_or_path)
    frame = render_frame(project, t)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.save(output)
    return output
