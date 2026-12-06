"""Weighted 2D skeleton and mesh deformation for the Ralle proof-of-concept.

The rig deliberately has no cut-out limbs.  A single continuous drawing is
bound to a small skeleton with smooth skin weights, then deformed with linear
blend skinning.  The resulting vertex displacement is interpolated to a dense
field and sampled with an inverse map, so the texture remains continuous even
around shoulders, hips and the neck.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import cv2
import numpy as np
from PIL import Image, ImageDraw

# Rest joints in texture pixels (835 x 1200).  The drawing is a three-quarter
# view facing screen-right, matching the approved expression sheet.
REST: dict[str, tuple[float, float]] = {
    "root": (430.0, 780.0),
    "chest": (430.0, 540.0),
    "neck": (452.0, 452.0),
    "head": (500.0, 278.0),
    "shoulder_l": (345.0, 535.0),
    "elbow_l": (282.0, 625.0),
    "hand_l": (306.0, 726.0),
    "shoulder_r": (535.0, 535.0),
    "elbow_r": (650.0, 625.0),
    "hand_r": (626.0, 726.0),
    "hip_l": (394.0, 782.0),
    "knee_l": (380.0, 945.0),
    "ankle_l": (382.0, 1112.0),
    "foot_l": (337.0, 1166.0),
    "hip_r": (481.0, 782.0),
    "knee_r": (500.0, 945.0),
    "ankle_r": (512.0, 1112.0),
    "foot_r": (567.0, 1166.0),
    "tail0": (340.0, 805.0),
    "tail1": (232.0, 860.0),
    "tail2": (145.0, 946.0),
    "tail3": (102.0, 1048.0),
}

BONES: list[tuple[str, str, str, float]] = [
    # name, head joint, tail joint, influence radius
    ("pelvis", "root", "chest", 165.0),
    ("chest", "chest", "neck", 145.0),
    ("neck", "neck", "head", 105.0),
    ("head", "head", "head", 190.0),
    ("upper_arm_l", "shoulder_l", "elbow_l", 86.0),
    ("forearm_l", "elbow_l", "hand_l", 76.0),
    ("upper_arm_r", "shoulder_r", "elbow_r", 86.0),
    ("forearm_r", "elbow_r", "hand_r", 76.0),
    ("thigh_l", "hip_l", "knee_l", 110.0),
    ("shin_l", "knee_l", "ankle_l", 86.0),
    ("foot_l", "ankle_l", "foot_l", 75.0),
    ("thigh_r", "hip_r", "knee_r", 110.0),
    ("shin_r", "knee_r", "ankle_r", 86.0),
    ("foot_r", "ankle_r", "foot_r", 75.0),
    ("tail_a", "tail0", "tail1", 82.0),
    ("tail_b", "tail1", "tail2", 78.0),
    ("tail_c", "tail2", "tail3", 74.0),
]

HEAD_BONE = "head"


@dataclass(frozen=True)
class GlassPose:
    joints: dict[str, tuple[float, float]]
    squash: float = 1.0


def _point_segment_distance(px: np.ndarray, py: np.ndarray,
                            ax: float, ay: float, bx: float, by: float) -> np.ndarray:
    abx, aby = bx - ax, by - ay
    apx, apy = px - ax, py - ay
    denom = abx * abx + aby * aby
    if denom < 1e-6:
        return np.hypot(apx, apy)
    t = np.clip((apx * abx + apy * aby) / denom, 0.0, 1.0)
    return np.hypot(apx - t * abx, apy - t * aby)


def _bone_geometry(name: str, joints: dict[str, tuple[float, float]]) -> tuple[float, float, float, float]:
    lookup = {b[0]: b for b in BONES}
    _, a, b, _ = lookup[name]
    ax, ay = joints[a]
    bx, by = joints[b]
    if name == "head":
        # The head bone is a short neck-to-skull segment; the influence radius
        # carries the cap, ears and hair.
        bx, by = ax + 55.0, ay - 150.0
    return ax, ay, bx, by


@dataclass(frozen=True)
class Mesh:
    cols: int
    rows: int
    rest: np.ndarray          # (rows+1, cols+1, 2)
    weights: np.ndarray       # (rows+1, cols+1, bones)
    bone_names: tuple[str, ...]


def _smooth_weights(weights: np.ndarray, iterations: int = 3) -> np.ndarray:
    w = weights.copy()
    for _ in range(iterations):
        padded = np.pad(w, ((1, 1), (1, 1), (0, 0)), mode="edge")
        w = (padded[:-2, :-2] + padded[:-2, 1:-1] + padded[:-2, 2:]
             + padded[1:-1, :-2] + padded[1:-1, 1:-1] + padded[1:-1, 2:]
             + padded[2:, :-2] + padded[2:, 1:-1] + padded[2:, 2:]) / 9.0
    return w / np.maximum(w.sum(axis=2, keepdims=True), 1e-7)


def build_mesh(width: int, height: int, cols: int = 44, rows: int = 62) -> Mesh:
    xs = np.linspace(0.0, width - 1.0, cols + 1, dtype=np.float32)
    ys = np.linspace(0.0, height - 1.0, rows + 1, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)
    rest = np.stack((gx, gy), axis=-1)
    names = tuple(b[0] for b in BONES)
    radii = np.array([b[3] for b in BONES], dtype=np.float32)[None, None, :]
    weights = np.zeros((rows + 1, cols + 1, len(BONES)), dtype=np.float32)
    for idx, (name, _, _, _) in enumerate(BONES):
        ax, ay, bx, by = _bone_geometry(name, REST)
        dist = _point_segment_distance(gx, gy, ax, ay, bx, by)
        weights[:, :, idx] = np.exp(-np.square(dist / radii[0, 0, idx]))
    # The head is a large rigid region; keep neck/torso influence out of the
    # eyes and cap so the face cannot shear during a head turn.
    head_dist = _point_segment_distance(gx, gy, *(_bone_geometry("head", REST)))
    head_weight = np.clip(1.0 - head_dist / 215.0, 0.0, 1.0) ** 0.6
    head_idx = names.index("head")
    weights[:, :, head_idx] = np.maximum(weights[:, :, head_idx], head_weight * 4.2)
    weights = _smooth_weights(weights, iterations=3)
    top = np.argsort(-weights, axis=2)[:, :, :4]
    sparse = np.zeros_like(weights)
    np.put_along_axis(sparse, top, np.take_along_axis(weights, top, axis=2), axis=2)
    sparse /= np.maximum(sparse.sum(axis=2, keepdims=True), 1e-7)
    return Mesh(cols=cols, rows=rows, rest=rest, weights=sparse, bone_names=names)


def _matrix_for_bone(rest: dict[str, tuple[float, float]],
                     pose: dict[str, tuple[float, float]],
                     head_joint: str, tail_joint: str) -> np.ndarray:
    ax, ay = rest[head_joint]
    bx, by = rest[tail_joint]
    rax, ray = pose[head_joint]
    rbx, rby = pose[tail_joint]
    va = np.array([bx - ax, by - ay], dtype=np.float64)
    vb = np.array([rbx - rax, rby - ray], dtype=np.float64)
    len_a = max(1e-6, float(np.linalg.norm(va)))
    len_b = max(1e-6, float(np.linalg.norm(vb)))
    theta = math.atan2(vb[1], vb[0]) - math.atan2(va[1], va[0])
    scale = float(np.clip(len_b / len_a, 0.72, 1.35))
    c, s = math.cos(theta) * scale, math.sin(theta) * scale
    m = np.array([[c, -s], [s, c]], dtype=np.float64)
    t = np.array([rax, ray], dtype=np.float64) - m @ np.array([ax, ay], dtype=np.float64)
    return np.concatenate((m, t[:, None]), axis=1)


def deform(mesh: Mesh, pose: GlassPose) -> np.ndarray:
    """Linear blend skinning of every mesh vertex."""
    rest = mesh.rest.astype(np.float64)
    out = np.zeros_like(rest)
    for idx, name in enumerate(mesh.bone_names):
        if name == "head":
            m = _matrix_for_bone(REST, pose.joints, "neck", "head")
        else:
            bone = next(b for b in BONES if b[0] == name)
            m = _matrix_for_bone(REST, pose.joints, bone[1], bone[2])
        p = rest.reshape(-1, 2)
        q = (m[:, :2] @ p.T).T + m[:, 2]
        out += mesh.weights[:, :, idx, None] * q.reshape(rest.shape)
    # Global squash and stretch around the pelvis.  Volume is approximately
    # preserved in 2D by scaling x with the inverse square root of y.
    s = max(0.82, min(1.18, float(pose.squash)))
    root = np.array(pose.joints["root"], dtype=np.float64)
    out[..., 0] = root[0] + (out[..., 0] - root[0]) / math.sqrt(s)
    out[..., 1] = root[1] + (out[..., 1] - root[1]) * s
    return out.astype(np.float32)


def warp(texture: Image.Image, mesh: Mesh, posed: np.ndarray,
         inverse_iterations: int = 24) -> Image.Image:
    """Warp the continuous texture with the deformed mesh.

    The mesh is a deformation field, not a visible collection of patches.  A
    dense inverse map is solved by fixed-point iteration, which avoids the
    holes and edge tearing of a forward triangle splat.
    """
    w, h = texture.size
    rest = mesh.rest
    dx = posed[..., 0] - rest[..., 0]
    dy = posed[..., 1] - rest[..., 1]
    dx_full = cv2.resize(dx, (w, h), interpolation=cv2.INTER_CUBIC)
    dy_full = cv2.resize(dy, (w, h), interpolation=cv2.INTER_CUBIC)
    # A tiny local fold (especially around the eye during a head turn) makes
    # the fixed-point inverse map jump to a second pre-image.  Smoothing the
    # field keeps the inverse single-valued without visibly softening motion.
    dx_full = cv2.GaussianBlur(dx_full, (0, 0), 8.0)
    dy_full = cv2.GaussianBlur(dy_full, (0, 0), 8.0)
    xs = np.arange(w, dtype=np.float32)[None, :].repeat(h, axis=0)
    ys = np.arange(h, dtype=np.float32)[:, None].repeat(w, axis=1)
    sx, sy = xs.copy(), ys.copy()
    for _ in range(inverse_iterations):
        ddx = cv2.remap(dx_full, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        ddy = cv2.remap(dy_full, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sx = xs - ddx
        sy = ys - ddy
    arr = np.asarray(texture.convert("RGBA"))
    warped = cv2.remap(arr, sx, sy, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return Image.fromarray(warped, "RGBA")


def smoothstep(a: float, b: float, t: float) -> float:
    if b <= a:
        return 1.0 if t >= b else 0.0
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return float(x * x * (3.0 - 2.0 * x))


def _hermite(p0: float, p1: float, m0: float, m1: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * p0 + (t3 - 2 * t2 + t) * m0
            + (-2 * t3 + 3 * t2) * p1 + (t3 - t2) * m1)


def interpolate_keys(keys: list[tuple[float, dict[str, tuple[float, float]]]], t: float,
                     squash_keys: list[tuple[float, float]] | None = None) -> GlassPose:
    """Cubic interpolation in parameter space; no rendered-frame blending."""
    if not keys:
        raise ValueError("at least one animation key is required")
    if t <= keys[0][0]:
        joints = keys[0][1]
    elif t >= keys[-1][0]:
        joints = keys[-1][1]
    else:
        i = next(j for j in range(len(keys) - 1) if keys[j][0] <= t <= keys[j + 1][0])
        t0, a = keys[i]
        t1, b = keys[i + 1]
        u = (t - t0) / max(1e-6, t1 - t0)
        joints = {}
        for name in a:
            p0, p1 = a[name], b[name]
            # Catmull-Rom tangents from the neighbouring keys.
            pm = keys[max(0, i - 1)][1][name]
            pn = keys[min(len(keys) - 1, i + 2)][1][name]
            m0x = (p1[0] - pm[0]) / max(1e-6, t1 - keys[max(0, i - 1)][0]) * (t1 - t0)
            m0y = (p1[1] - pm[1]) / max(1e-6, t1 - keys[max(0, i - 1)][0]) * (t1 - t0)
            m1x = (pn[0] - p0[0]) / max(1e-6, keys[min(len(keys) - 1, i + 2)][0] - t0) * (t1 - t0)
            m1y = (pn[1] - p0[1]) / max(1e-6, keys[min(len(keys) - 1, i + 2)][0] - t0) * (t1 - t0)
            joints[name] = (_hermite(p0[0], p1[0], m0x, m1x, u),
                            _hermite(p0[1], p1[1], m0y, m1y, u))
    squash = 1.0
    if squash_keys:
        if t <= squash_keys[0][0]:
            squash = squash_keys[0][1]
        elif t >= squash_keys[-1][0]:
            squash = squash_keys[-1][1]
        else:
            for i in range(len(squash_keys) - 1):
                a, va = squash_keys[i]
                b, vb = squash_keys[i + 1]
                if a <= t <= b:
                    u = (t - a) / max(1e-6, b - a)
                    u = u * u * (3 - 2 * u)
                    squash = va + (vb - va) * u
                    break
    return GlassPose(joints=joints, squash=squash)


def debug_mesh(texture: Image.Image, mesh: Mesh, posed: np.ndarray, pose: GlassPose,
               path) -> None:
    """Draw the rest mesh and the posed mesh over the character for QA."""
    out = Image.new("RGB", texture.size, (236, 226, 202))
    out.paste(texture, (0, 0), texture)
    d = ImageDraw.Draw(out)
    step = 2
    for r in range(0, mesh.rows + 1, step):
        pts = [(float(posed[r, c, 0]), float(posed[r, c, 1])) for c in range(mesh.cols + 1)]
        d.line(pts, fill=(20, 150, 255), width=1)
    for c in range(0, mesh.cols + 1, step):
        pts = [(float(posed[r, c, 0]), float(posed[r, c, 1])) for r in range(mesh.rows + 1)]
        d.line(pts, fill=(20, 150, 255), width=1)
    for name in ("root", "chest", "neck", "head", "shoulder_l", "elbow_l",
                 "shoulder_r", "elbow_r", "hip_l", "knee_l", "hip_r", "knee_r"):
        x, y = pose.joints[name]
        d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 40, 40), width=2)
    out.save(path)


def overlay_frames(frames: Iterable[Image.Image], path, columns: int = 4) -> None:
    frames = list(frames)
    if not frames:
        return
    w, h = frames[0].size
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGB", (w * columns, h * rows), (18, 14, 18))
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % columns) * w, (i // columns) * h), frame)
    sheet.save(path, quality=94)
