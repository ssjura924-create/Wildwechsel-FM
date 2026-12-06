"""Procedural motion helpers for the approved Ralle pose library.

The module does not draw a character. It maps the existing pose drawings into
walk/run cycles and sit/stand transitions, with smooth interpolation and a
foot-plant bounce. A future frame renderer can consume ``MotionState``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


@dataclass(frozen=True)
class MotionState:
    pose: str
    next_pose: str
    blend: float
    x: float = 0.5
    y: float = 0.9
    scale: float = 1.0
    flip: bool = False
    lean: float = 0.0


@dataclass(frozen=True)
class PoseKey:
    time: float
    pose: str
    blend: float = 0.35


SIT_DOWN = (
    PoseKey(0.0, "idle"),
    PoseKey(0.55, "3q", 0.40),
    PoseKey(1.35, "couch", 0.55),
)

STAND_UP = (
    PoseKey(0.0, "couch"),
    PoseKey(0.55, "3q", 0.45),
    PoseKey(1.25, "idle", 0.50),
)


def sample_keys(keys: tuple[PoseKey, ...], t: float) -> MotionState:
    if not keys:
        raise ValueError("At least one pose key is required")
    if t <= keys[0].time:
        return MotionState(keys[0].pose, keys[0].pose, 0.0)
    for previous, current in zip(keys, keys[1:]):
        if previous.time <= t < current.time:
            span = max(0.001, current.time - previous.time)
            p = smoothstep((t - previous.time) / span)
            return MotionState(previous.pose, current.pose, p)
    last = keys[-1]
    return MotionState(last.pose, last.pose, 1.0)


def locomotion(phase: float, running: bool = False) -> MotionState:
    """A two-beat cycle built from the approved run drawing.

    The pose is mirrored on alternating beats; vertical bounce and lean are
    procedural. This keeps the artwork unchanged and gives immediate motion
    coverage until dedicated walk keys are drawn.
    """
    beat = math.sin(phase * math.pi)
    bounce = abs(math.sin(phase * math.pi)) * (0.035 if running else 0.018)
    return MotionState(
        pose="run",
        next_pose="run",
        blend=0.0,
        y=0.90 - bounce,
        scale=1.02 if running else 1.0,
        flip=beat < 0,
        lean=0.08 if running else 0.035,
    )


def sit_down(t: float) -> MotionState:
    return sample_keys(SIT_DOWN, t)


def stand_up(t: float) -> MotionState:
    return sample_keys(STAND_UP, t)
