#!/usr/bin/env python3
"""Reusable 2D vector rig for Ralle.

The rig is hierarchical and pose-driven:
  tail -> legs -> hips -> torso -> arms -> head
Arms use two-bone IK, legs use explicit hip/knee/foot angles, the tail uses
three animated segments, and the face exposes blink, eye look, brows and a
continuous mouth parameter set driven by German visemes.

All geometry and colours come from the locked character library, so the rig
cannot drift away from Ralle's canonical design.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ralle_library as lib  # noqa: E402

P = lib.P
INK = lib.INK
O = lib.OUTFITS["signature"]

# ------------------------------------------------------------------ helpers


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0.0, 1.0)


def smooth(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease(a: float, b: float, t: float) -> float:
    return lerp(a, b, smooth(t))


def mix(a: dict, b: dict, t: float) -> dict:
    return {k: lerp(a[k], b[k], t) for k in a}


# --------------------------------------------------------------- mouth data

VISEMES = {
    "REST": dict(w=0.95, open=0.02, round=0.00, smile=0.15, teeth=0.00, tongue=0.00),
    "A":    dict(w=1.05, open=0.85, round=0.10, smile=0.25, teeth=0.50, tongue=0.70),
    "E":    dict(w=1.15, open=0.50, round=0.00, smile=0.40, teeth=0.80, tongue=0.20),
    "I":    dict(w=1.20, open=0.30, round=0.00, smile=0.45, teeth=0.90, tongue=0.10),
    "O":    dict(w=0.85, open=0.65, round=0.80, smile=0.10, teeth=0.20, tongue=0.50),
    "U":    dict(w=0.65, open=0.40, round=0.90, smile=0.05, teeth=0.00, tongue=0.40),
    "M":    dict(w=0.95, open=0.02, round=0.00, smile=0.10, teeth=0.00, tongue=0.00),
    "F":    dict(w=1.00, open=0.12, round=0.00, smile=0.15, teeth=0.90, tongue=0.00),
    "L":    dict(w=1.00, open=0.25, round=0.10, smile=0.25, teeth=0.50, tongue=0.40),
}

EXPRESSIONS = {
    "neutral":   dict(brow_raise=0,  brow_angle=0,   eye_open=1.00, smile=0.15, head_tilt=0,  head_rot=0),
    "skeptical": dict(brow_raise=4,  brow_angle=-8,  eye_open=0.82, smile=-0.10, head_tilt=4, head_rot=0),
    "surprised": dict(brow_raise=12, brow_angle=0,   eye_open=1.28, smile=0.30, head_tilt=-3, head_rot=0),
    "deadpan":   dict(brow_raise=-2, brow_angle=0,   eye_open=0.62, smile=0.00, head_tilt=-2, head_rot=0),
    "smug":      dict(brow_raise=2,  brow_angle=-6,  eye_open=0.72, smile=0.60, head_tilt=5,  head_rot=0),
    "amused":    dict(brow_raise=6,  brow_angle=0,   eye_open=0.92, smile=0.85, head_tilt=-4, head_rot=0),
    "annoyed":   dict(brow_raise=-4, brow_angle=-12, eye_open=0.70, smile=-0.30, head_tilt=0,  head_rot=0),
}


def mix_expr(a: str, b: str, t: float) -> dict:
    return mix(EXPRESSIONS[a], EXPRESSIONS[b], t)


# ------------------------------------------------------------------- state

@dataclass
class RigState:
    x: float = 0.0
    y: float = 0.0
    scale: float = 1.0
    body_rot: float = 0.0
    breath: float = 0.0
    head_rot: float = 0.0
    head_tilt: float = 0.0
    head_x: float = 0.0
    head_y: float = 0.0
    look_x: float = 0.0
    look_y: float = 0.0
    blink: float = 0.0
    wink: float = 0.0
    brow_raise: float = 0.0
    brow_angle: float = 0.0
    eye_open: float = 1.0
    smile: float = 0.15
    mouth: dict = field(default_factory=lambda: dict(VISEMES["REST"]))
    left_target: tuple[float, float] = (-150.0, 85.0)
    right_target: tuple[float, float] = (150.0, 60.0)
    left_kind: str = "normal"
    right_kind: str = "normal"
    left_bend: int = -1
    right_bend: int = 1
    thigh_l: float = 15.0
    thigh_r: float = -15.0
    knee_l: float = -15.0
    knee_r: float = 15.0
    foot_l: float = 0.0
    foot_r: float = 0.0
    tail_phase: float = 0.0
    tail_amp: float = 1.0
    remote: bool = True
    left_hold: str = "none"
    right_hold: str = "none"


# --------------------------------------------------------------------- IK

def solve_ik(sx: float, sy: float, tx: float, ty: float,
             l1: float, l2: float, bend: int = 1) -> tuple[float, float]:
    """Two-bone IK in SVG coordinates (+y down). Returns shoulder/elbow degrees."""
    dx, dy = tx - sx, ty - sy
    d = math.hypot(dx, dy)
    d = clamp(d, abs(l1 - l2) + 0.5, l1 + l2 - 0.5)
    base = math.atan2(-dx, dy)
    cos_a = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.acos(clamp(cos_a, -1.0, 1.0))
    cos_b = (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2)
    b = math.acos(clamp(cos_b, -1.0, 1.0))
    shoulder = base - bend * a
    elbow = bend * (math.pi - b)
    return math.degrees(shoulder), math.degrees(elbow)


# ------------------------------------------------------------------- parts

def _paw(side: int, kind: str, remote: bool, hold: str = "none") -> str:
    rot = {"point": 90, "up": 180, "thumb": 0}.get(kind, 0)
    out = [f'<g transform="rotate({rot})">', lib.paw(0, 0, kind, side)]
    if hold == "chip":
        out.append(
            f'<g transform="translate(0,-6) rotate(-12)">'
            f'<path d="M -16 4 L 0 -16 L 18 2 L 2 16 Z" fill="#F2A93B" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M -6 0 L 8 6" stroke="#C97A22" stroke-width="2"/>'
            f'</g>'
        )
    if remote:
        out.append(
            f'<g transform="translate(0,6) rotate(12)">'
            f'<rect x="-14" y="-34" width="28" height="70" rx="8" fill="#2A2A30" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="0" cy="-18" r="6" fill="{P["teal"]}"/>'
            f'<circle cx="0" cy="0" r="5" fill="{P["yellow"]}"/>'
            f'<circle cx="0" cy="16" r="5" fill="{P["purple_light"]}"/>'
            f'<rect x="-9" y="28" width="18" height="5" rx="2" fill="#8B9099"/>'
            f'</g>'
        )
    out.append("</g>")
    return "".join(out)


def _arm(side: int, target: tuple[float, float], kind: str,
         remote: bool, bend: int, hold: str = "none") -> str:
    sx, sy = side * 135.0, -175.0
    sh, el = solve_ik(sx, sy, target[0], target[1], 150.0, 140.0, bend)
    out = [f'<g transform="translate({sx},{sy}) rotate({sh})">']
    out.append(f'<path d="M 0 0 L 0 150" fill="none" stroke="{INK}" stroke-width="82" stroke-linecap="round"/>')
    out.append(f'<path d="M 0 0 L 0 150" fill="none" stroke="{O["sleeve"]}" stroke-width="72" stroke-linecap="round"/>')
    out.append(f'<path d="M 0 0 L 0 150" fill="none" stroke="{O["stripe1"]}" stroke-width="72" stroke-dasharray="30 118" stroke-dashoffset="48" stroke-linecap="butt"/>')
    out.append(f'<path d="M 0 0 L 0 150" fill="none" stroke="{O["stripe2"]}" stroke-width="72" stroke-dasharray="14 134" stroke-dashoffset="80" stroke-linecap="butt"/>')
    out.append(f'<g transform="translate(0,150) rotate({el})">')
    out.append(f'<path d="M 0 0 L 0 140" fill="none" stroke="{INK}" stroke-width="78" stroke-linecap="round"/>')
    out.append(f'<path d="M 0 0 L 0 140" fill="none" stroke="{O["sleeve"]}" stroke-width="68" stroke-linecap="round"/>')
    out.append(f'<g transform="translate(0,140)">{_paw(side, kind, remote, hold)}</g>')
    out.append("</g></g>")
    return "".join(out)


def _leg(side: int, thigh: float, knee: float, foot: float) -> str:
    hip = side * 90.0
    flip = 1 if side > 0 else -1
    stripe = 36 * side
    out = [f'<g transform="translate({hip},30) rotate({thigh})">']
    out.append(f'<path d="M 0 0 L 0 140" fill="none" stroke="{INK}" stroke-width="90" stroke-linecap="round"/>')
    out.append(f'<path d="M 0 0 L 0 140" fill="none" stroke="{O["pants"]}" stroke-width="82" stroke-linecap="round"/>')
    out.append(f'<path d="M {stripe} 12 L {stripe} 128" stroke="{P["purple"]}" stroke-width="6" stroke-linecap="round" opacity="0.9"/>')
    out.append(f'<g transform="translate(0,140) rotate({knee})">')
    out.append(f'<path d="M 0 0 L 0 135" fill="none" stroke="{INK}" stroke-width="82" stroke-linecap="round"/>')
    out.append(f'<path d="M 0 0 L 0 135" fill="none" stroke="{O["pants"]}" stroke-width="74" stroke-linecap="round"/>')
    out.append(f'<path d="M {stripe} 12 L {stripe} 123" stroke="{P["purple"]}" stroke-width="6" stroke-linecap="round" opacity="0.9"/>')
    out.append(f'<g transform="translate(0,135) rotate({foot})">')
    out.append(lib.shoe(0, 0, O["shoe"], O["accent"], flip))
    out.append("</g></g></g>")
    return "".join(out)


def _tail(phase: float, amp: float) -> str:
    a1 = -(12.0 + 8.0 * math.sin(phase)) * amp
    a2 = -(20.0 + 10.0 * math.sin(phase - 0.7)) * amp
    a3 = -(26.0 + 12.0 * math.sin(phase - 1.4)) * amp

    def seg(d: str, width: int, dash: str, offset: int, inner: str = "") -> str:
        return (
            f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{width+8}" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{P["fur_dark"]}" stroke-width="{width}" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{P["mask"]}" stroke-width="{width}" '
            f'stroke-dasharray="{dash}" stroke-dashoffset="{offset}" stroke-linecap="butt"/>'
            f"{inner}"
        )

    inner = (
        f'<g transform="translate(0,0) rotate({a3})">'
        + seg("M 0 0 Q -34 6 -52 40", 46, "12 32", 8)
        + "</g>"
    )
    mid = (
        f'<g transform="translate(0,0) rotate({a2})">'
        + seg("M 0 0 Q -50 12 -78 62", 62, "16 44", 12, inner)
        + "</g>"
    )
    return (
        f'<g transform="translate(-255,55) rotate({a1})">'
        + seg("M 0 0 Q -50 12 -78 62", 76, "19 50", 14, mid)
        + "</g>"
    )


def _eye(cx: float, cy: float, blink: float, look_x: float,
         look_y: float, eye_open: float) -> str:
    open_scale = clamp(eye_open * (1.0 - blink), 0.0, 1.0)
    if open_scale < 0.08:
        return (
            f'<path d="M {cx-34} {cy} Q {cx} {cy+8} {cx+34} {cy}" fill="none" '
            f'stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
        )
    out = [f'<g transform="translate({cx},{cy}) scale(1,{open_scale:.4f}) translate({-cx},{-cy})">']
    out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="36" ry="42" fill="{P["white"]}" stroke="{INK}" stroke-width="5"/>')
    out.append(f'<g transform="translate({look_x},{look_y})">')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="{P["iris"]}"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="{P["nose"]}"/>')
    out.append(f'<circle cx="{cx-7}" cy="{cy-9}" r="6" fill="{P["white"]}"/>')
    out.append(f'<circle cx="{cx+7}" cy="{cy+5}" r="3" fill="{P["white"]}"/>')
    out.append("</g></g>")
    if open_scale < 0.78:
        out.append(
            f'<path d="M {cx-34} {cy-2} Q {cx} {cy+4} {cx+34} {cy-2}" fill="none" '
            f'stroke="{INK}" stroke-width="5" opacity="{1.0-open_scale:.2f}"/>'
        )
    return "".join(out)


def _brow(cx: float, cy: float, raise_: float, angle: float, side: int) -> str:
    a = angle * (-side)
    return (
        f'<g transform="translate({cx},{cy-raise_}) rotate({a})">'
        f'<path d="M -30 0 Q 0 -8 30 0" fill="none" stroke="{INK}" '
        f'stroke-width="8" stroke-linecap="round"/></g>'
    )


def _mouth(params: dict, expr_smile: float) -> str:
    w = params["w"]
    open_ = params["open"]
    round_ = params["round"]
    smile = clamp(params["smile"] + expr_smile * 0.55, -1.0, 1.0)
    teeth = params["teeth"]
    tongue = params["tongue"]
    cy = 92.0
    width = 34.0 * w * (1.0 - 0.25 * round_)
    corner = cy - 10.0 * smile
    mid = cy + 4.0 * smile
    if open_ < 0.06:
        return (
            f'<path d="M {-width} {corner} Q 0 {mid+6} {width} {corner}" fill="none" '
            f'stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
        )
    bottom = cy + 12.0 + open_ * 45.0
    d = (
        f'M {-width} {corner} Q 0 {mid} {width} {corner} '
        f'Q {width*(1-0.15*round_)} {bottom} 0 {bottom+6} '
        f'Q {-width*(1-0.15*round_)} {bottom} {-width} {corner} Z'
    )
    out = [f'<path d="{d}" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>']
    if teeth > 0.05:
        th = 8.0 + 10.0 * teeth
        out.append(
            f'<path d="M {-width*0.9} {corner+1} Q 0 {mid} {width*0.9} {corner+1} '
            f'L {width*0.8} {corner+1+th} Q 0 {mid+th*0.8} {-width*0.8} {corner+1+th} Z" '
            f'fill="{P["white"]}" stroke="{INK}" stroke-width="2.5"/>'
        )
    if tongue > 0.05:
        out.append(
            f'<ellipse cx="0" cy="{bottom-6}" rx="{width*0.5*tongue}" '
            f'ry="{5+6*tongue}" fill="{P["tongue"]}"/>'
        )
    return "".join(out)


def _head(s: RigState) -> str:
    parts = [lib.ear(-1), lib.ear(1)]
    parts.append(f'<path d="{lib.HEAD}" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    parts.append(f'<path d="M -156 40 L -196 58 L -166 66 L -198 88 L -160 92" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    parts.append(f'<path d="M 156 40 L 196 58 L 166 66 L 198 88 L 160 92" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    parts.append(f'<path d="{lib.MASK}" fill="{P["mask"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    parts.append(f'<ellipse cx="-58" cy="-66" rx="34" ry="18" fill="{P["cream"]}" stroke="{INK}" stroke-width="3" transform="rotate(-10 -58 -66)"/>')
    parts.append(f'<ellipse cx="58" cy="-66" rx="34" ry="18" fill="{P["cream"]}" stroke="{INK}" stroke-width="3" transform="rotate(10 58 -66)"/>')
    parts.append(_brow(-58, -58, s.brow_raise, s.brow_angle, -1))
    parts.append(_brow(58, -58, s.brow_raise, s.brow_angle, 1))
    blink_l = s.blink
    blink_r = s.blink
    if s.wink > 0:
        blink_l = max(blink_l, s.wink)
    parts.append(_eye(-58, -10, blink_l, s.look_x, s.look_y, s.eye_open))
    parts.append(_eye(58, -10, blink_r, s.look_x, s.look_y, s.eye_open))
    parts.append(f'<ellipse cx="0" cy="66" rx="92" ry="66" fill="{P["cream"]}" stroke="{INK}" stroke-width="6"/>')
    parts.append(f'<path d="{lib.NOSE}" transform="translate(0,30)" fill="{P["nose"]}" stroke="{INK}" stroke-width="3"/>')
    parts.append(f'<ellipse cx="-10" cy="32" rx="7" ry="4" fill="{P["white"]}" opacity="0.55"/>')
    parts.append(_mouth(s.mouth, s.smile))
    for dy in (-14, 0, 14):
        parts.append(f'<path d="M -84 {62+dy} L -160 {48+dy}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
        parts.append(f'<path d="M 84 {62+dy} L 160 {48+dy}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    parts.append(lib.cap_svg())
    return (
        f'<g transform="translate({s.head_x},{-350+s.head_y}) rotate({s.head_rot} 0 170)">'
        f'<g transform="rotate({s.head_tilt} 0 0)">{"".join(parts)}</g></g>'
    )


TORSO_RIG = (
    "M -120 -190 C -175 -170 -195 -100 -188 -30 C -182 30 -150 62 0 70 "
    "C 150 62 182 30 188 -30 C 195 -100 175 -170 120 -190 "
    "C 80 -203 -80 -203 -120 -190 Z"
)


def _torso(s: RigState) -> str:
    out = [f'<rect x="-44" y="-250" width="88" height="95" rx="20" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6"/>']
    out.append(f'<rect x="-126" y="20" width="252" height="60" rx="26" fill="{O["pants"]}" stroke="{INK}" stroke-width="6"/>')
    out.append('<clipPath id="torso-clip"><path d="' + TORSO_RIG + '"/></clipPath>')
    out.append(f'<path d="{TORSO_RIG}" fill="{O["torso"]}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    out.append('<g clip-path="url(#torso-clip)">')
    out.append(f'<path d="M -210 -108 L 210 -48" stroke="{O["stripe1"]}" stroke-width="42"/>')
    out.append(f'<path d="M -210 -28 L 210 12" stroke="{O["stripe2"]}" stroke-width="20"/>')
    out.append("</g>")
    out.append(f'<path d="{TORSO_RIG}" fill="none" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    out.append(f'<path d="M -64 -190 L 0 -130 L -32 -194 Z" fill="{O["collar"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    out.append(f'<path d="M 64 -190 L 0 -130 L 32 -194 Z" fill="{O["collar"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    out.append(f'<line x1="0" y1="-184" x2="0" y2="62" stroke="#C9CDD2" stroke-width="6"/>')
    for yy in range(-170, 55, 26):
        out.append(f'<line x1="-5" y1="{yy}" x2="5" y2="{yy}" stroke="#8B9099" stroke-width="3"/>')
    return "".join(out)


def rig_svg(s: RigState) -> str:
    breath_y = s.breath * 2.2
    out = [f'<g transform="translate({s.x},{s.y}) scale({s.scale}) rotate({s.body_rot})">']
    out.append(_tail(s.tail_phase, s.tail_amp))
    out.append(_leg(-1, s.thigh_l, s.knee_l, s.foot_l))
    out.append(_leg(1, s.thigh_r, s.knee_r, s.foot_r))
    out.append(f'<g transform="translate(0,{breath_y})">')
    out.append(_torso(s))
    out.append(_arm(-1, s.left_target, s.left_kind, False, s.left_bend, s.left_hold))
    out.append(_arm(1, s.right_target, s.right_kind, s.remote, s.right_bend, s.right_hold))
    out.append(_head(s))
    out.append("</g></g>")
    return "".join(out)


def svg_document(w: int, h: int, inner: str, bg: str | None = None) -> str:
    back = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">{back}{inner}</svg>'
    )


def demo(out: Path) -> None:
    """Render a small state sheet so the rig can be inspected quickly."""
    import subprocess
    out.mkdir(parents=True, exist_ok=True)
    states = [
        ("idle", RigState(x=300, y=620, scale=0.72)),
        ("point", RigState(x=900, y=620, scale=0.72, head_rot=10, look_x=8,
                           right_target=(255, -245), right_kind="point",
                           brow_raise=8, smile=0.4)),
        ("shrug", RigState(x=1500, y=620, scale=0.72,
                           left_target=(-215, -85), right_target=(215, -85),
                           left_kind="up", right_kind="up", brow_raise=4,
                           head_tilt=6, smile=0.0)),
        ("wink", RigState(x=300, y=1220, scale=0.72, head_rot=0, look_x=0,
                          wink=1.0, smile=0.7, brow_raise=3)),
        ("laugh", RigState(x=900, y=1220, scale=0.72, blink=1.0, smile=0.9,
                           brow_raise=8, head_tilt=-5)),
        ("surprised", RigState(x=1500, y=1220, scale=0.72, brow_raise=12,
                               eye_open=1.3, smile=0.3, head_tilt=-3,
                               mouth=dict(VISEMES["O"]))),
    ]
    parts = []
    for i, (name, st) in enumerate(states):
        parts.append(rig_svg(st))
        parts.append(
            f'<text x="{st.x}" y="{st.y+250}" font-family="DejaVu Sans" '
            f'font-size="26" font-weight="bold" fill="{INK}" text-anchor="middle">{name}</text>'
        )
    doc = svg_document(1800, 1560, "".join(parts), bg="#F3EAD6")
    svg_path = out / "ralle-rig-demo.svg"
    png_path = out / "ralle-rig-demo.png"
    svg_path.write_text(doc, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-o", str(png_path), str(svg_path)], check=True)
    print("wrote", png_path)


if __name__ == "__main__":
    demo(Path(__file__).resolve().parents[1] / "output" / "rig-test")
