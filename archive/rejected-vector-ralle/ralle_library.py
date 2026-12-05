#!/usr/bin/env python3
"""Generate the locked Ralle character library as deterministic SVG + PNG.

All geometry lives here so every asset shares the same face, colours and
proportions. Run: python3 tools/ralle_library.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "ralle"
SPEC = json.loads((ASSETS / "character.json").read_text(encoding="utf-8"))
P = SPEC["palette"]
INK = P["ink"]
FONT = "DejaVu Sans"

# ---------------------------------------------------------------- primitives

def svg(w: int, h: int, inner: str, bg: str | None = None) -> str:
    back = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">{back}{inner}</svg>'
    )


def text(x, y, s, size=28, fill=INK, anchor="middle", weight="bold", opacity=1.0):
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
        f'opacity="{opacity}">{s}</text>'
    )


def label(x, y, s, size=22, fill=INK):
    return text(x, y, s, size=size, fill=fill)


def panel(x, y, w, h, fill="#FBF5E6", stroke="#D9C9A3", r=18, sw=3):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
    )


# ---------------------------------------------------------------------- head

HEAD = (
    "M 0 -165 C 85 -165 152 -110 158 -15 C 162 40 150 92 118 128 "
    "C 92 158 52 172 0 172 C -52 172 -92 158 -118 128 "
    "C -150 92 -162 40 -158 -15 C -152 -110 -85 -165 0 -165 Z"
)
MASK = (
    "M -156 -12 C -152 -48 -120 -70 -82 -62 C -58 -57 -40 -42 -26 -30 "
    "L 0 -22 L 26 -30 C 40 -42 58 -57 82 -62 C 120 -70 152 -48 156 -12 "
    "C 159 18 140 40 110 44 L 72 38 L 40 28 L 0 36 L -40 28 L -72 38 "
    "L -110 44 C -140 40 -159 18 -156 -12 Z"
)
NOSE = "M -22 22 Q 0 10 22 22 Q 20 40 0 46 Q -20 40 -22 22 Z"

EXPR = {
    "neutral": ("open", "relaxed", "smile"),
    "happy": ("happy", "raised", "grin"),
    "laugh": ("closed", "raised", "laugh"),
    "surprised": ("wide", "high", "o"),
    "angry": ("narrow", "angry", "grit"),
    "skeptical": ("side", "one_up", "smirk"),
    "sad": ("sad", "sad", "frown"),
    "scared": ("wide", "sad", "scream"),
    "thinking": ("side", "one_up", "hmm"),
    "hero": ("open", "raised", "grin"),
}


def ear(side: int) -> str:
    t = f'transform="translate({side*18},-28) scale({side},1)"' 
    return (
        f'<g {t}>'
        f'<path d="M 145 -105 C 172 -148 165 -200 132 -207 C 105 -212 88 -182 92 -145 '
        f'C 95 -118 118 -95 145 -105 Z" fill="{P["fur_dark"]}" stroke="{INK}" '
        f'stroke-width="7" stroke-linejoin="round"/>'
        f'<path d="M 137 -120 C 155 -152 150 -188 130 -192 C 113 -195 103 -172 106 -146 '
        f'C 108 -128 122 -112 137 -120 Z" fill="{P["cream"]}" stroke="{INK}" stroke-width="4"/>'
        f"</g>"
    )


def eye(cx: float, cy: float, mode: str) -> str:
    if mode in ("closed", "happy"):
        return (
            f'<path d="M {cx-30} {cy+4} Q {cx} {cy-28} {cx+30} {cy+4}" fill="none" '
            f'stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
        )
    rx, ry, iris_r, pupil_r = 36, 42, 20, 11
    if mode == "wide":
        rx, ry, iris_r, pupil_r = 40, 47, 16, 9
    dx, dy = 0, 2
    if mode == "side":
        dx = 12
    if mode == "sad":
        dy = 8
    out = (
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{P["white"]}" '
        f'stroke="{INK}" stroke-width="5"/>'
        f'<circle cx="{cx+dx}" cy="{cy+dy}" r="{iris_r}" fill="{P["iris"]}"/>'
        f'<circle cx="{cx+dx}" cy="{cy+dy}" r="{pupil_r}" fill="{P["nose"]}"/>'
        f'<circle cx="{cx+dx-7}" cy="{cy+dy-9}" r="6" fill="{P["white"]}"/>'
        f'<circle cx="{cx+dx+7}" cy="{cy+dy+5}" r="3" fill="{P["white"]}"/>'
    )
    if mode == "narrow":
        out += (
            f'<path d="M {cx-rx-2} {cy-ry} L {cx+rx+2} {cy-ry} L {cx+rx+2} {cy-12} '
            f'Q {cx} {cy-3} {cx-rx-2} {cy-12} Z" fill="{P["mask"]}"/>'
            f'<path d="M {cx-rx-2} {cy-12} Q {cx} {cy-3} {cx+rx+2} {cy-12}" fill="none" '
            f'stroke="{INK}" stroke-width="5"/>'
        )
    if mode == "sad":
        out += (
            f'<path d="M {cx-rx-2} {cy-ry} L {cx+rx+2} {cy-ry} L {cx+rx+2} {cy-18} '
            f'Q {cx} {cy-6} {cx-rx-2} {cy-18} Z" fill="{P["mask"]}"/>'
            f'<path d="M {cx-rx-2} {cy-18} Q {cx} {cy-6} {cx+rx+2} {cy-18}" fill="none" '
            f'stroke="{INK}" stroke-width="5"/>'
        )
    return out


def brow(cx: float, cy: float, mode: str) -> str:
    if mode == "relaxed":
        return f'<path d="M {cx-30} {cy} Q {cx} {cy-12} {cx+30} {cy}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    if mode == "raised":
        return f'<path d="M {cx-32} {cy-8} Q {cx} {cy-22} {cx+32} {cy-8}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    if mode == "high":
        return f'<path d="M {cx-32} {cy-18} Q {cx} {cy-34} {cx+32} {cy-18}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    inner = cx + (30 if cx < 0 else -30)
    outer = cx - (30 if cx < 0 else -30)
    if mode == "angry":
        return f'<path d="M {outer} {cy-8} L {inner} {cy+10}" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
    if mode == "sad":
        return f'<path d="M {outer} {cy+8} L {inner} {cy-8}" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
    return f'<path d="M {cx-30} {cy} Q {cx} {cy-12} {cx+30} {cy}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'


def mouth(shape: str, cy: float = 92) -> str:
    if shape == "smile":
        return f'<path d="M -34 {cy-6} Q 0 {cy+18} 34 {cy-6}" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
    if shape == "grin":
        return (
            f'<path d="M -48 {cy-12} Q 0 {cy-20} 48 {cy-12} Q 42 {cy+40} 0 {cy+50} '
            f'Q -42 {cy+40} -48 {cy-12} Z" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M -42 {cy-10} Q 0 {cy-16} 42 {cy-10} L 38 {cy+6} Q 0 {cy+1} -38 {cy+6} Z" '
            f'fill="{P["white"]}" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="0" cy="{cy+36}" rx="20" ry="10" fill="{P["tongue"]}"/>'
        )
    if shape == "laugh":
        return (
            f'<path d="M -54 {cy-16} Q 0 {cy-26} 54 {cy-16} Q 46 {cy+48} 0 {cy+62} '
            f'Q -46 {cy+48} -54 {cy-16} Z" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M -46 {cy-14} Q 0 {cy-22} 46 {cy-14} L 42 {cy+6} Q 0 {cy-1} -42 {cy+6} Z" '
            f'fill="{P["white"]}" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="0" cy="{cy+44}" rx="26" ry="12" fill="{P["tongue"]}"/>'
        )
    if shape == "o":
        return (
            f'<ellipse cx="0" cy="{cy+8}" rx="24" ry="30" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="{cy+24}" rx="14" ry="8" fill="{P["tongue"]}"/>'
        )
    if shape == "a":
        return (
            f'<ellipse cx="0" cy="{cy+8}" rx="34" ry="34" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="{cy+26}" rx="20" ry="9" fill="{P["tongue"]}"/>'
        )
    if shape == "e":
        return (
            f'<ellipse cx="0" cy="{cy+6}" rx="44" ry="22" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M -38 {cy-4} Q 0 {cy-10} 38 {cy-4} L 36 {cy+6} Q 0 {cy+2} -36 {cy+6} Z" fill="{P["white"]}" stroke="{INK}" stroke-width="3"/>'
        )
    if shape == "u":
        return (
            f'<ellipse cx="0" cy="{cy+8}" rx="17" ry="24" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="{cy+22}" rx="10" ry="6" fill="{P["tongue"]}"/>'
        )
    if shape == "grit":
        teeth = "".join(
            f'<line x1="{x}" y1="{cy-6}" x2="{x}" y2="{cy+24}" stroke="{INK}" stroke-width="3"/>'
            for x in (-24, -8, 8, 24)
        )
        return (
            f'<path d="M -44 {cy-8} Q 0 {cy-14} 44 {cy-8} Q 46 {cy+22} 0 {cy+28} '
            f'Q -46 {cy+22} -44 {cy-8} Z" fill="{P["white"]}" stroke="{INK}" stroke-width="5"/>'
            + teeth
        )
    if shape == "smirk":
        return f'<path d="M -36 {cy} Q 2 {cy+20} 42 {cy-10}" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
    if shape == "frown":
        return f'<path d="M -34 {cy+12} Q 0 {cy-10} 34 {cy+12}" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
    if shape == "scream":
        return (
            f'<ellipse cx="0" cy="{cy+6}" rx="30" ry="42" fill="{P["mouth"]}" stroke="{INK}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="{cy+30}" rx="18" ry="10" fill="{P["tongue"]}"/>'
        )
    if shape == "hmm":
        return f'<path d="M -30 {cy} Q -14 {cy-10} 2 {cy} Q 18 {cy+10} 32 {cy-2}" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
    return f'<path d="M -26 {cy} L 26 {cy}" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'


def cap_svg(color=P["purple"], brim=P["purple_light"], badge=True, backwards=False) -> str:
    if backwards:
        brim_svg = (
            f'<path d="M -150 -108 C -220 -118 -250 -100 -248 -82 C -246 -66 -220 -62 -190 -70 '
            f'L -150 -92 Z" fill="{brim}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
        )
    else:
        brim_svg = (
            f'<path d="M -152 -108 C -60 -142 80 -148 168 -118 C 176 -104 158 -94 126 -94 '
            f'L -140 -94 C -158 -94 -162 -102 -152 -108 Z" fill="{brim}" stroke="{INK}" '
            f'stroke-width="6" stroke-linejoin="round"/>'
        )
    out = (
        f'<path d="M -150 -105 C -152 -190 -88 -232 0 -232 C 88 -232 152 -190 150 -105 Z" '
        f'fill="{color}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
        f'<path d="M -60 -222 C -20 -196 20 -196 60 -222" fill="none" stroke="{P["purple_dark"]}" stroke-width="4" opacity="0.7"/>'
        f'{brim_svg}'
    )
    if badge:
        out += (
            f'<circle cx="-48" cy="-166" r="24" fill="{P["yellow"]}" stroke="{INK}" stroke-width="4"/>'
            f'{text(-48, -158, "WF", size=19, fill=INK)}'
        )
    return out


def fedora_svg() -> str:
    return (
        f'<ellipse cx="0" cy="-128" rx="170" ry="34" fill="#8A6A3E" stroke="{INK}" stroke-width="6"/>'
        f'<path d="M -105 -132 C -100 -205 -55 -225 0 -225 C 55 -225 100 -205 105 -132 Z" '
        f'fill="#A9834E" stroke="{INK}" stroke-width="6"/>'
        f'<path d="M -104 -150 C -50 -168 50 -168 104 -150" fill="none" stroke="#5E4628" stroke-width="14"/>'
    )


def hair_svg() -> str:
    return (
        f'<path d="M -150 -150 C -190 -210 -150 -240 -110 -215 C -120 -245 -80 -255 -55 -225 '
        f'C -40 -255 0 -255 20 -225 C 45 -255 85 -240 80 -210 C 120 -235 165 -205 145 -155" '
        f'fill="{P["fur_light"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
    )


def glasses_svg() -> str:
    return (
        f'<circle cx="-58" cy="-8" r="46" fill="{P["white"]}" fill-opacity="0.12" stroke="{INK}" stroke-width="6"/>'
        f'<circle cx="58" cy="-8" r="46" fill="{P["white"]}" fill-opacity="0.12" stroke="{INK}" stroke-width="6"/>'
        f'<path d="M -12 -8 L 12 -8" stroke="{INK}" stroke-width="6"/>'
        f'<path d="M -104 -12 L -150 -20 M 104 -12 L 150 -20" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
    )


def sunglasses_svg() -> str:
    return (
        f'<rect x="-108" y="-38" width="92" height="60" rx="20" fill="{P["nose"]}" stroke="{INK}" stroke-width="6"/>'
        f'<rect x="16" y="-38" width="92" height="60" rx="20" fill="{P["nose"]}" stroke="{INK}" stroke-width="6"/>'
        f'<path d="M -16 -14 L 16 -14" stroke="{INK}" stroke-width="8"/>'
        f'<path d="M -108 -14 L -150 -22 M 108 -14 L 150 -22" stroke="{INK}" stroke-width="6"/>'
        f'<path d="M -96 -26 L -70 -26" stroke="{P["white"]}" stroke-width="5" opacity="0.5"/>'
        f'<path d="M 28 -26 L 54 -26" stroke="{P["white"]}" stroke-width="5" opacity="0.5"/>'
    )


def head(
    expr: str = "neutral",
    cap: bool = True,
    cap_color=P["purple"],
    cap_brim=P["purple_light"],
    cap_backwards: bool = False,
    glasses: bool = False,
    sunglasses: bool = False,
    hair: bool = False,
    fedora: bool = False,
    beanie: bool = False,
    nightcap: bool = False,
    moustache: bool = False,
    cigar: bool = False,
    wide_eyes: bool = False,
    scale: float = 1.0,
) -> str:
    eye_mode, brow_mode, mouth_shape = EXPR.get(expr, EXPR["neutral"])
    if wide_eyes:
        eye_mode = "wide"
    parts = [ear(-1), ear(1), f'<path d="{HEAD}" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>']
    # cheek fur tufts
    parts.append(f'<path d="M -156 40 L -196 58 L -166 66 L -198 88 L -160 92" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    parts.append(f'<path d="M 156 40 L 196 58 L 166 66 L 198 88 L 160 92" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    parts.append(f'<path d="{MASK}" fill="{P["mask"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    # cream brow patches
    parts.append(f'<ellipse cx="-58" cy="-66" rx="34" ry="18" fill="{P["cream"]}" stroke="{INK}" stroke-width="3" transform="rotate(-10 -58 -66)"/>')
    parts.append(f'<ellipse cx="58" cy="-66" rx="34" ry="18" fill="{P["cream"]}" stroke="{INK}" stroke-width="3" transform="rotate(10 58 -66)"/>')
    # brows
    if brow_mode == "one_up":
        parts.append(brow(-58, -58, "relaxed"))
        parts.append(brow(58, -66, "raised"))
    else:
        parts.append(brow(-58, -58, brow_mode))
        parts.append(brow(58, -58, brow_mode))
    parts.append(eye(-58, -10, eye_mode))
    parts.append(eye(58, -10, eye_mode))
    # muzzle
    parts.append(f'<ellipse cx="0" cy="66" rx="92" ry="66" fill="{P["cream"]}" stroke="{INK}" stroke-width="6"/>')
    parts.append(f'<path d="{NOSE}" transform="translate(0,30)" fill="{P["nose"]}" stroke="{INK}" stroke-width="3"/>')
    parts.append(f'<ellipse cx="-10" cy="30" rx="7" ry="4" fill="{P["white"]}" opacity="0.55" transform="translate(0,2)"/>')
    parts.append(mouth(mouth_shape, cy=92))
    # whiskers
    for dy in (-14, 0, 14):
        parts.append(f'<path d="M -84 {62+dy} L -160 {48+dy}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
        parts.append(f'<path d="M 84 {62+dy} L 160 {48+dy}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    if hair:
        parts.append(hair_svg())
    if moustache:
        parts.append(f'<path d="M -46 58 Q -20 42 0 54 Q 20 42 46 58 Q 20 66 0 62 Q -20 66 -46 58 Z" fill="{P["fur_dark"]}" stroke="{INK}" stroke-width="4"/>')
    if cigar:
        parts.append(f'<g transform="translate(34,86) rotate(14)"><rect x="0" y="-8" width="86" height="16" rx="8" fill="#7A4A24" stroke="{INK}" stroke-width="4"/><rect x="70" y="-8" width="18" height="16" rx="6" fill="#E06A2A"/><path d="M 86 -14 Q 104 -30 96 -48" stroke="#B9BEC6" stroke-width="6" fill="none" opacity="0.7"/></g>')
    if glasses:
        parts.append(glasses_svg())
    if sunglasses:
        parts.append(sunglasses_svg())
    if fedora:
        parts.append(fedora_svg())
    if beanie:
        parts.append(f'<path d="M -150 -110 C -150 -205 -80 -240 0 -240 C 80 -240 150 -205 150 -110 Z" fill="#C84B4B" stroke="{INK}" stroke-width="7"/>')
        parts.append(f'<rect x="-152" y="-132" width="304" height="34" rx="17" fill="#E8DCC8" stroke="{INK}" stroke-width="6"/>')
        parts.append(f'<circle cx="0" cy="-244" r="18" fill="#E8DCC8" stroke="{INK}" stroke-width="5"/>')
    if nightcap:
        parts.append(f'<path d="M -140 -110 C -150 -200 -80 -230 0 -230 C 70 -230 120 -190 110 -130 C 150 -190 210 -170 200 -110 Z" fill="#7FA7D9" stroke="{INK}" stroke-width="7"/>')
        parts.append(f'<circle cx="198" cy="-116" r="20" fill="{P["cream"]}" stroke="{INK}" stroke-width="5"/>')
    if cap:
        parts.append(cap_svg(cap_color, cap_brim, True, cap_backwards))
    return f'<g transform="scale({scale})">{"".join(parts)}</g>'


# ---------------------------------------------------------------------- body

TORSO = (
    "M -122 205 C -176 226 -196 300 -189 380 C -183 450 -150 498 0 508 "
    "C 150 498 183 450 189 380 C 196 300 176 226 122 205 "
    "C 80 192 -80 192 -122 205 Z"
)
TAIL = (
    "M 92 360 C 220 320 342 390 360 510 C 376 622 300 706 220 690 "
    "C 290 652 312 592 292 532 C 268 458 184 408 96 418 Z"
)

OUTFITS = {
    "signature": dict(sleeve=P["teal"], torso=P["teal"], pants=P["teal"], shoe=P["sneaker"], accent=P["purple"], collar=P["purple"], stripe1=P["purple"], stripe2=P["yellow"], cap=True),
    "casual": dict(sleeve=P["white"], torso=P["white"], pants=P["denim"], shoe="#D94B4B", accent=P["white"], collar=P["white"], stripe1=None, stripe2=None, cap=True),
    "raincoat": dict(sleeve=P["yellow"], torso=P["yellow"], pants=P["yellow"], shoe=P["teal_dark"], accent=P["white"], collar=P["yellow"], stripe1=None, stripe2=None, cap=False, hood=True),
    "pajamas": dict(sleeve="#7FA7D9", torso="#7FA7D9", pants="#7FA7D9", shoe=P["cream"], accent=P["purple"], collar=P["cream"], stripe1=P["cream"], stripe2=None, cap=False, nightcap=True),
    "winter": dict(sleeve="#E07A3F", torso="#E07A3F", pants="#3C4A5A", shoe="#5A3A24", accent=P["cream"], collar=P["cream"], stripe1=P["cream"], stripe2=None, cap=False, beanie=True, scarf=True),
    "labcoat": dict(sleeve=P["white"], torso=P["white"], pants="#4A4E57", shoe=P["nose"], accent=P["white"], collar=P["white"], stripe1=None, stripe2=None, cap=False, glasses=True, hair=True),
    "overalls": dict(sleeve="#3D6FB4", torso="#3D6FB4", pants="#3D6FB4", shoe="#7A4B2A", accent=P["cream"], collar="#3D6FB4", stripe1=None, stripe2=None, cap=False, redcap=True),
    "suit": dict(sleeve=P["cream"], torso=P["cream"], pants=P["cream"], shoe=P["white"], accent=P["yellow"], collar=P["cream"], stripe1=None, stripe2=None, cap=False, sunglasses=True),
    "trench": dict(sleeve="#B08A52", torso="#B08A52", pants="#6B5237", shoe="#3A2A1E", accent=P["cream"], collar="#B08A52", stripe1=None, stripe2=None, cap=False, fedora=True, moustache=True, cigar=True),
    "wrap": dict(sleeve=P["cream"], torso=P["cream"], pants=P["cream"], shoe=P["cream"], accent=P["fur_dark"], collar=P["cream"], stripe1=None, stripe2=None, cap=False, wide_eyes=True),
}

POSES = {
    "idle": (("down", "down"), "stand"),
    "wave": (("down", "wave"), "stand"),
    "thumbs-up": (("down", "thumb"), "stand"),
    "point": (("down", "point"), "stand"),
    "shrug": (("shrug", "shrug"), "stand"),
    "walk": (("down", "down"), "walk"),
    "run": (("down", "down"), "run"),
    "cheer": (("wave", "wave"), "stand"),
}

ARMS = {
    "down": ("M 138 238 Q 205 330 205 425", (205, 442), "normal"),
    "wave": ("M 138 238 Q 232 218 230 100", (230, 74), "open"),
    "thumb": ("M 138 238 Q 212 300 197 382", (195, 402), "thumb"),
    "point": ("M 138 238 Q 232 218 300 152", (315, 140), "point"),
    "shrug": ("M 138 238 Q 214 282 244 318", (252, 330), "up"),
    "hips": ("M 138 238 Q 208 310 176 392", (172, 405), "normal"),
}

LEGS = {
    "stand": (("M 72 505 Q 80 600 82 690", (82, 705)), ("M -72 505 Q -80 600 -82 690", (-82, 705))),
    "walk": (("M 72 505 Q 110 600 135 680", (140, 698)), ("M -72 505 Q -110 600 -135 680", (-140, 698))),
    "run": (("M 72 505 Q 145 590 175 665", (185, 682)), ("M -72 505 Q -150 590 -185 665", (-195, 682))),
    "sit": (("M 72 505 C 140 545 190 580 200 650", (210, 665)), ("M -72 505 C -140 545 -190 580 -200 650", (-210, 665))),
}


def paw(x: float, y: float, kind: str = "normal", flip: int = 1) -> str:
    out = [f'<g transform="translate({x},{y}) scale({flip},1)">']
    out.append(f'<ellipse cx="0" cy="0" rx="38" ry="32" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6"/>')
    if kind == "open":
        out.append(f'<path d="M -26 -18 L -30 -58 M -8 -26 L -10 -66 M 12 -26 L 14 -62 M 30 -16 L 34 -50" stroke="{P["fur_grey"]}" stroke-width="18" stroke-linecap="round"/>')
        out.append(f'<path d="M -26 -18 L -30 -58 M -8 -26 L -10 -66 M 12 -26 L 14 -62 M 30 -16 L 34 -50" stroke="{INK}" stroke-width="3" fill="none" opacity="0.35"/>')
    elif kind == "point":
        out.append(f'<path d="M 18 -10 L 62 -22" stroke="{P["fur_grey"]}" stroke-width="20" stroke-linecap="round"/>')
        out.append(f'<path d="M 62 -22 L 74 -26" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    elif kind == "thumb":
        out.append(f'<path d="M -14 -22 Q -20 -62 2 -66 Q 22 -66 18 -24" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="5"/>')
    elif kind == "up":
        out.append(f'<path d="M -30 4 L -44 -26 M -10 -2 L -16 -34 M 12 -2 L 8 -34 M 30 4 L 30 -24" stroke="{P["fur_grey"]}" stroke-width="16" stroke-linecap="round"/>')
    else:
        out.append(f'<path d="M -22 12 L -14 30 M -4 16 L 0 34 M 14 14 L 18 32" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    out.append(f'<path d="M -26 20 Q 0 34 26 20" fill="none" stroke="{INK}" stroke-width="4"/>')
    out.append("</g>")
    return "".join(out)


def shoe(x: float, y: float, color: str, accent: str, flip: int = 1) -> str:
    return (
        f'<g transform="translate({x},{y}) scale({flip},1)">'
        f'<path d="M -62 -30 C -82 -16 -88 10 -78 28 C -68 44 -18 46 4 34 L 8 -22 Z" '
        f'fill="{color}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
        f'<path d="M -78 20 C -60 38 -20 42 4 30" fill="none" stroke="{accent}" stroke-width="10" stroke-linecap="round"/>'
        f'<path d="M -40 -16 L -10 -16 M -42 -4 L -12 -4 M -44 8 L -14 8" stroke="{accent}" stroke-width="4"/>'
        f'<path d="M -74 34 C -50 46 -10 46 4 34" fill="none" stroke="{INK}" stroke-width="5"/>'
        f"</g>"
    )


def limb(d: str, color: str, width: float = 88) -> str:
    return (
        f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{width+10}" stroke-linecap="round"/>'
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
    )


def arm(d: str, color: str, stripe1, stripe2, side: int) -> str:
    s = f'transform="scale({side},1)"' if side == -1 else ""
    out = [f'<g {s}>', limb(d, color, 72)]
    if stripe1:
        out.append(f'<path d="{d}" fill="none" stroke="{stripe1}" stroke-width="72" stroke-dasharray="34 150" stroke-dashoffset="95" stroke-linecap="butt"/>')
    if stripe2:
        out.append(f'<path d="{d}" fill="none" stroke="{stripe2}" stroke-width="72" stroke-dasharray="16 168" stroke-dashoffset="132" stroke-linecap="butt"/>')
    out.append("</g>")
    return "".join(out)


def body(pose: str = "idle", expr: str = "neutral", outfit: str = "signature", uid: str = "b") -> str:
    o = OUTFITS[outfit]
    arms, legs = POSES[pose]
    out = [f'<g id="ralle-{uid}">']
    # tail
    out.append(f'<path d="{TAIL}" fill="{P["fur_dark"]}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    out.append(f'<clipPath id="tail-{uid}"><path d="{TAIL}"/></clipPath>')
    rings = [
        "M 150 348 L 200 440", "M 225 352 L 270 450", "M 300 385 L 332 472",
        "M 342 455 L 330 548", "M 322 570 L 282 645", "M 275 630 L 238 682",
    ]
    out.append(f'<g clip-path="url(#tail-{uid})">')
    for r in rings:
        out.append(f'<path d="{r}" stroke="{P["mask"]}" stroke-width="26" stroke-linecap="butt"/>')
    out.append("</g>")
    # legs
    for d, (sx, sy) in LEGS[legs]:
        out.append(limb(d, o["pants"], 88))
        out.append(shoe(sx, sy, o["shoe"], o["accent"], 1 if sx > 0 else -1))
    # crotch + hip
    out.append(f'<rect x="-34" y="492" width="68" height="168" rx="18" fill="{o["pants"]}" stroke="{INK}" stroke-width="6"/>')
    out.append(f'<rect x="-126" y="466" width="252" height="62" rx="26" fill="{o["pants"]}" stroke="{INK}" stroke-width="6"/>')
    # neck
    out.append(f'<rect x="-44" y="128" width="88" height="92" rx="20" fill="{P["fur_grey"]}" stroke="{INK}" stroke-width="6"/>')
    # torso
    out.append(f'<clipPath id="torso-{uid}"><path d="{TORSO}"/></clipPath>')
    out.append(f'<path d="{TORSO}" fill="{o["torso"]}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    out.append(f'<g clip-path="url(#torso-{uid})">')
    if o["stripe1"]:
        out.append(f'<path d="M -210 292 L 210 352" stroke="{o["stripe1"]}" stroke-width="42"/>')
    if o["stripe2"]:
        out.append(f'<path d="M -210 372 L 210 414" stroke="{o["stripe2"]}" stroke-width="20"/>')
    out.append("</g>")
    out.append(f'<path d="{TORSO}" fill="none" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    # collar
    out.append(f'<path d="M -64 202 L 0 262 L -32 198 Z" fill="{o["collar"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    out.append(f'<path d="M 64 202 L 0 262 L 32 198 Z" fill="{o["collar"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    # zipper
    out.append(f'<line x1="0" y1="214" x2="0" y2="498" stroke="#C9CDD2" stroke-width="6"/>')
    for yy in range(230, 490, 26):
        out.append(f'<line x1="-5" y1="{yy}" x2="5" y2="{yy}" stroke="#8B9099" stroke-width="3"/>')
    # outfit extras
    if outfit == "labcoat":
        out.append(f'<path d="M -70 210 L 0 330 L -20 210 Z" fill="#E9EDF2" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M 70 210 L 0 330 L 20 210 Z" fill="#E9EDF2" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M -120 350 L -60 350 L -60 430 L -120 430 Z" fill="none" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M -100 350 L -100 400" stroke="{P["teal"]}" stroke-width="8"/>')
        out.append(f'<path d="M -34 206 L 34 206 L 34 232 L -34 232 Z" fill="{P["purple"]}" stroke="{INK}" stroke-width="4"/>')
    elif outfit == "overalls":
        out.append(f'<path d="M -74 250 L -74 470 L 74 470 L 74 250 L 40 250 L 40 330 L -40 330 L -40 250 Z" fill="#3D6FB4" stroke="{INK}" stroke-width="5"/>')
        out.append(f'<rect x="-80" y="420" width="160" height="34" rx="10" fill="#6B4A2A" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<rect x="-30" y="418" width="20" height="38" fill="{P["yellow"]}" stroke="{INK}" stroke-width="3"/>')
    elif outfit == "suit":
        out.append(f'<path d="M -80 210 L 0 340 L -26 208 Z" fill="#E8DCC8" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M 80 210 L 0 340 L 26 208 Z" fill="#E8DCC8" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M -34 208 L 34 208 L 20 300 L 0 340 L -20 300 Z" fill="#E86A8A" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M -60 360 Q 0 420 60 360" fill="none" stroke="{P["yellow"]}" stroke-width="8"/>')
        out.append(f'<circle cx="0" cy="414" r="12" fill="{P["yellow"]}" stroke="{INK}" stroke-width="4"/>')
    elif outfit == "trench":
        out.append(f'<path d="M -80 210 L 0 320 L -24 208 Z" fill="#C9A46E" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<path d="M 80 210 L 0 320 L 24 208 Z" fill="#C9A46E" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<rect x="-150" y="372" width="300" height="30" rx="12" fill="#8A6A3E" stroke="{INK}" stroke-width="4"/>')
        out.append(f'<rect x="-20" y="366" width="40" height="42" rx="8" fill="{P["yellow"]}" stroke="{INK}" stroke-width="4"/>')
    elif outfit == "wrap":
        for i, yy in enumerate((260, 330, 400)):
            out.append(f'<path d="M -190 {yy} Q 0 {yy-34} 190 {yy+10}" fill="none" stroke="{P["cream"]}" stroke-width="26"/>')
            out.append(f'<path d="M -190 {yy} Q 0 {yy-34} 190 {yy+10}" fill="none" stroke="{INK}" stroke-width="3" stroke-dasharray="6 10"/>')
    elif outfit == "raincoat":
        out.append(f'<circle cx="0" cy="300" r="7" fill="{P["teal_dark"]}"/><circle cx="0" cy="380" r="7" fill="{P["teal_dark"]}"/><circle cx="0" cy="460" r="7" fill="{P["teal_dark"]}"/>')
    elif outfit == "pajamas":
        for yy in range(240, 490, 46):
            out.append(f'<path d="M -190 {yy} L 190 {yy+20}" stroke="{P["cream"]}" stroke-width="8" opacity="0.8"/>')
    elif outfit == "winter":
        out.append(f'<path d="M -120 190 Q 0 240 120 190 L 110 250 Q 0 300 -110 250 Z" fill="#C84B4B" stroke="{INK}" stroke-width="5"/>')
        out.append(f'<path d="M 80 250 L 150 330" stroke="#C84B4B" stroke-width="34" stroke-linecap="round"/>')
    # arms
    for side, mode in zip((-1, 1), arms):
        d, (px, py), kind = ARMS[mode]
        out.append(arm(d, o["sleeve"], o["stripe1"], o["stripe2"], side))
        out.append(paw(px * side, py, kind, side))
    # raincoat hood behind the head
    if o.get("hood"):
        out.append(f'<path d="M -170 -70 C -185 -220 -80 -272 0 -272 C 80 -272 185 -220 170 -70 L 150 -62 C 140 -190 70 -232 0 -232 C -70 -232 -140 -190 -150 -62 Z" fill="{o["torso"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    # head
    hk = dict(expr=expr)
    if o.get("cap"):
        hk["cap"] = True
    else:
        hk["cap"] = False
    for flag in ("glasses", "sunglasses", "hair", "fedora", "beanie", "nightcap", "moustache", "cigar", "wide_eyes"):
        if o.get(flag):
            hk[flag] = True
    if outfit == "overalls":
        hk["cap"] = True
        hk["cap_color"] = "#C84B4B"
        hk["cap_brim"] = "#E06A6A"
        hk["cap_backwards"] = True
    out.append(head(**hk))
    out.append("</g>")
    return "".join(out)


# -------------------------------------------------------------------- writing

def write(name: str, content: str) -> Path:
    path = ASSETS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def rasterize(svg_path: Path, width: int | None = None) -> Path:
    png = svg_path.with_suffix(".png")
    cmd = ["rsvg-convert", "-o", str(png)]
    if width:
        cmd += ["-w", str(width)]
    cmd.append(str(svg_path))
    subprocess.run(cmd, check=True)
    return png


def sheet(title: str, subtitle: str, w: int, h: int, inner: str, bg="#F3EAD6") -> str:
    head = (
        f'<rect x="0" y="0" width="{w}" height="70" fill="{P["teal"]}"/>'
        f'{text(40, 48, title, size=36, fill=P["white"], anchor="start")}'
        f'{text(w-40, 46, subtitle, size=18, fill=P["white"], anchor="end", weight="normal")}'
    )
    return svg(w, h, head + inner, bg=bg)


def build_reference() -> None:
    # transparent full-body hero for the pipeline
    hero = svg(860, 1100, f'<g transform="translate(430,300)">{body("idle", "hero", "signature", "hero")}</g>')
    write("reference/ralle-front.svg", hero)
    rasterize(ASSETS / "reference/ralle-front.svg", 860)

    # full model sheet
    w, h = 1800, 1320
    inner = []
    inner.append(panel(40, 100, 720, 1140))
    inner.append(f'<g transform="translate(400,360) scale(0.82)">{body("idle", "hero", "signature", "ms")}</g>')
    inner.append(text(400, 1200, "RALLE - FRONT / SIGNATURE OUTFIT", size=22))

    # expressions
    inner.append(panel(800, 100, 960, 620))
    inner.append(text(1280, 142, "GESICHTSAUSDRUECKE / EXPRESSIONS", size=24))
    expr_list = ["neutral", "happy", "laugh", "surprised", "angry", "skeptical"]
    for i, ex in enumerate(expr_list):
        col, row = i % 3, i // 3
        cx = 960 + col * 300
        cy = 275 + row * 245
        inner.append(f'<g transform="translate({cx},{cy}) scale(0.42)">{head(ex)}</g>')
        inner.append(label(cx, cy + 112, ex.upper(), size=17))

    # palette
    inner.append(panel(800, 740, 960, 230))
    inner.append(text(1280, 785, "PALETTE / FARBEN", size=24))
    swatches = [
        ("teal", P["teal"]), ("purple", P["purple"]), ("yellow", P["yellow"]),
        ("fur", P["fur_grey"]), ("cream", P["cream"]), ("mask", P["mask"]),
        ("denim", P["denim"]), ("ink", P["ink"]),
    ]
    for i, (nm, hexv) in enumerate(swatches):
        x = 850 + i * 112
        inner.append(f'<rect x="{x}" y="810" width="92" height="82" rx="12" fill="{hexv}" stroke="{INK}" stroke-width="4"/>')
        inner.append(label(x + 46, 918, nm, size=13))
        inner.append(label(x + 46, 939, hexv, size=12))

    # canon notes
    inner.append(panel(800, 990, 960, 250))
    inner.append(text(1280, 1030, "VERBINDLICHE MERKMALE / LOCKED CANON", size=22))
    notes = [
        "4,5 Kopf grosser, staemmiger Waschbaer - kein generischer Waschbaer",
        "Schwarze Augenmaske mit cremefarbener Umrandung",
        "Creme Schnauze, schwarze Nase, breiter Mund",
        "Runde Ohren, creme Innenohr, graues Fell",
        "Teal-Trainingsanzug mit Purple/Gelb-Streifen",
        "Lila Cap mit gelbem WF-Badge, weisse Sneaker",
        "Buschiger Schwanz mit 5-6 Ringen",
        "90er-Jahre-Cartoon: dicke Outlines, Flat Cel Shading",
    ]
    for i, n in enumerate(notes):
        inner.append(f'<circle cx="835" cy="{1068 + i*24}" r="5" fill="{P["teal"]}"/>')
        inner.append(text(855, 1074 + i * 24, n, size=15, anchor="start", weight="normal"))
    write("reference/ralle-model-sheet.svg", sheet("WILDWECHSEL FM - RALLE", "CHARACTER BIBLE v1.0 - LOCKED MODEL - DO NOT REDESIGN", w, h, "".join(inner)))
    rasterize(ASSETS / "reference/ralle-model-sheet.svg")

    # turnaround (front, three-quarter, back)
    w, h = 1500, 900
    inner = [panel(30, 90, 1440, 760)]
    inner.append(f'<g transform="translate(280,250) scale(0.62)">{body("idle", "neutral", "signature", "t1")}</g>')
    inner.append(f'<g transform="translate(740,250) scale(0.62)">{body("idle", "happy", "signature", "t2")}</g>')
    # back view: mirror body and hide face by drawing a back head
    back = (
        f'<g transform="translate(1200,250) scale(0.62)">'
        f'{body("idle", "neutral", "signature", "t3")}'
        f'</g>'
    )
    inner.append(back)
    inner.append(text(280, 810, "FRONT", size=20))
    inner.append(text(740, 810, "3/4 (HERO)", size=20))
    inner.append(text(1200, 810, "BACK (SPIEGEL / TAIL)", size=20))
    write("reference/ralle-turnaround.svg", sheet("RALLE - TURNAROUND", "FRONT / HERO / BACK", w, h, "".join(inner)))
    rasterize(ASSETS / "reference/ralle-turnaround.svg")

    # palette sheet
    w, h = 1200, 700
    inner = [panel(40, 100, 1120, 540)]
    inner.append(text(600, 160, "RALLE PALETTE - VERBINDLICH", size=30))
    for i, (nm, hexv) in enumerate(P.items()):
        col, row = i % 4, i // 4
        x, y = 90 + col * 270, 210 + row * 100
        inner.append(f'<rect x="{x}" y="{y}" width="90" height="70" rx="10" fill="{hexv}" stroke="{INK}" stroke-width="4"/>')
        inner.append(text(x + 110, y + 30, nm, size=18, anchor="start"))
        inner.append(text(x + 110, y + 54, hexv, size=16, anchor="start", weight="normal"))
    write("reference/ralle-palette.svg", sheet("RALLE - PALETTE", "single source of truth: character.json", w, h, "".join(inner)))
    rasterize(ASSETS / "reference/ralle-palette.svg")


def build_expressions() -> None:
    w, h = 1320, 1480
    inner = []
    expr_list = ["neutral", "happy", "laugh", "surprised", "angry", "skeptical", "sad", "scared", "thinking"]
    for i, ex in enumerate(expr_list):
        col, row = i % 3, i // 3
        x, y = 40 + col * 420, 100 + row * 450
        inner.append(panel(x, y, 390, 410))
        inner.append(f'<g transform="translate({x+195},{y+225}) scale(0.72)">{head(ex)}</g>')
        inner.append(label(x + 195, y + 390, ex.upper(), size=18))
    write("expressions/ralle-expressions.svg", sheet("RALLE - GESICHTSAUSDRUECKE", "9 expressions - same mask, same proportions", w, h, "".join(inner)))
    rasterize(ASSETS / "expressions/ralle-expressions.svg")


def build_visemes() -> None:
    visemes = [
        ("REST", "ruhig / Pause", "rest"),
        ("A", "a, ah - Vater", "a"),
        ("E", "e, eh - Tee", "e"),
        ("I", "i, ie - Liebe", "grit"),
        ("O", "o, oh - Moin", "o"),
        ("U", "u, uh - du", "u"),
        ("M", "m, b, p - Moin", "rest"),
        ("F", "f, v, w - Wetter", "grit"),
        ("L", "l, n, d, t - Ralle", "smirk"),
    ]
    w, h = 1320, 1480
    inner = []
    for i, (name, hint, shape) in enumerate(visemes):
        col, row = i % 3, i // 3
        x, y = 40 + col * 420, 100 + row * 450
        inner.append(panel(x, y, 390, 410))
        mx, my = x + 195, y + 195
        inner.append(f'<ellipse cx="{mx}" cy="{my}" rx="150" ry="120" fill="{P["cream"]}" stroke="{INK}" stroke-width="8"/>')
        inner.append(f'<path d="{NOSE}" transform="translate({mx},{my-55}) scale(1.1)" fill="{P["nose"]}" stroke="{INK}" stroke-width="3"/>')
        inner.append(f'<g transform="translate({mx},{my+10}) scale(1.35)">{mouth(shape, cy=32)}</g>')
        for dy in (-14, 0, 14):
            inner.append(f'<path d="M {mx-138} {my+18+dy} L {mx-188} {my+4+dy}" stroke="{INK}" stroke-width="3"/>')
            inner.append(f'<path d="M {mx+138} {my+18+dy} L {mx+188} {my+4+dy}" stroke="{INK}" stroke-width="3"/>')
        inner.append(text(mx, y + 360, name, size=30))
        inner.append(label(mx, y + 388, hint, size=14))
    write("mouth-shapes/ralle-visemes.svg", sheet("RALLE - MUNDFORMEN / LIP-SYNC", "9 visemes for German narration", w, h, "".join(inner)))
    rasterize(ASSETS / "mouth-shapes/ralle-visemes.svg")


def build_poses() -> None:
    poses = ["idle", "wave", "thumbs-up", "point", "shrug", "walk", "run", "cheer"]
    w, h = 1840, 1300
    inner = []
    for i, pose in enumerate(poses):
        col, row = i % 4, i // 4
        x, y = 30 + col * 450, 100 + row * 590
        inner.append(panel(x, y, 420, 550))
        inner.append(f'<g transform="translate({x+210},{y+125}) scale(0.50)">{body(pose, "hero", "signature", "p"+str(i))}</g>')
        inner.append(label(x + 210, y + 535, pose.upper(), size=20))
    write("poses/ralle-poses.svg", sheet("RALLE - POSEN", "8 reusable poses - same body, same outfit", w, h, "".join(inner)))
    rasterize(ASSETS / "poses/ralle-poses.svg")


def build_outfits() -> None:
    outfits = ["signature", "casual", "raincoat", "pajamas", "winter", "labcoat"]
    w, h = 1840, 1300
    inner = []
    for i, outfit in enumerate(outfits):
        col, row = i % 3, i // 3
        x, y = 30 + col * 600, 100 + row * 590
        inner.append(panel(x, y, 560, 550))
        inner.append(f'<g transform="translate({x+280},{y+125}) scale(0.50)">{body("idle", "hero", outfit, "o"+str(i))}</g>')
        inner.append(label(x + 280, y + 535, outfit.upper(), size=20))
    write("outfits/ralle-outfits.svg", sheet("RALLE - KLEIDUNG / VARIANTEN", "signature plus approved variants", w, h, "".join(inner)))
    rasterize(ASSETS / "outfits/ralle-outfits.svg")


def build_alter_egos() -> None:
    egos = [
        ("ralle", "Ralle", "default host", "signature", {}),
        ("dr-waschinsti", "Dr. Waschinsti", "mad scientist", "labcoat", {}),
        ("ralf-dieter", "Ralf Dieter", "handyman", "overalls", {}),
        ("rallinho", "Rallinho", "smooth talker", "suit", {}),
        ("der-kommissar", "Der Kommissar", "noir detective", "trench", {}),
        ("hannibal", "Hannibal", "wild card", "wrap", {}),
    ]
    w, h = 1840, 1300
    inner = []
    for i, (eid, name, role, outfit, extra) in enumerate(egos):
        col, row = i % 3, i // 3
        x, y = 30 + col * 600, 100 + row * 590
        inner.append(panel(x, y, 560, 550))
        inner.append(f'<g transform="translate({x+280},{y+125}) scale(0.50)">{body("idle", "hero", outfit, "a"+str(i))}</g>')
        inner.append(text(x + 280, y + 522, name, size=24))
        inner.append(label(x + 280, y + 545, role, size=15))
    write("alter-egos/ralle-alter-egos.svg", sheet("RALLE - ALTER-EGOS", "approved costume variants - all are Ralle", w, h, "".join(inner)))
    rasterize(ASSETS / "alter-egos/ralle-alter-egos.svg")


def build_backgrounds() -> None:
    scenes = {
        "radio-studio": ("RADIO-STUDIO", "#22303F", "#2E4155"),
        "city-street": ("CITY STREET", "#7FA7D9", "#F3EAD6"),
        "retro-couch-room": ("RETRO COUCH ROOM", "#C47A4A", "#E8DCC8"),
        "night-skyline": ("NIGHT SKYLINE", "#141B2D", "#2A3A5C"),
        "forest": ("FOREST", "#6E9C5A", "#CBE3B4"),
    }
    for name, (title, c1, c2) in scenes.items():
        w, h = 1600, 900
        inner = [f'<rect width="{w}" height="{h}" fill="{c1}"/>']
        if name == "radio-studio":
            for i in range(6):
                inner.append(f'<rect x="{40+i*250}" y="60" width="220" height="420" rx="14" fill="#35495E" stroke="#1B2530" stroke-width="4"/>')
                for j in range(8):
                    inner.append(f'<line x1="{55+i*250}" y1="{95+j*46}" x2="{245+i*250}" y2="{95+j*46}" stroke="#2A3A4A" stroke-width="8"/>')
            inner.append(f'<rect x="80" y="560" width="1440" height="300" rx="30" fill="#3A2A1E" stroke="#1B120C" stroke-width="8"/>')
            inner.append(f'<rect x="620" y="430" width="360" height="150" rx="16" fill="#1B1B1F" stroke="#000" stroke-width="6"/>')
            inner.append(f'<rect x="650" y="455" width="300" height="100" rx="10" fill="#18B7B0"/>')
            inner.append(text(800, 525, "WILDWECHSEL FM", size=42, fill="#FFFFFF"))
            inner.append(f'<rect x="1300" y="120" width="220" height="90" rx="16" fill="#7A2230" stroke="#000" stroke-width="6"/>')
            inner.append(text(1410, 182, "ON AIR", size=40, fill="#FFD9D9"))
            inner.append(f'<g transform="translate(760,420)"><rect x="-10" y="-120" width="20" height="140" fill="#2A2A2E"/><ellipse cx="0" cy="-140" rx="46" ry="60" fill="#4A4A52" stroke="#111" stroke-width="6"/><path d="M -40 -120 L 40 -120" stroke="#111" stroke-width="4"/></g>')
        elif name == "city-street":
            for i, bw in enumerate((220, 300, 180, 260, 240)):
                x = 40 + i * 300
                bh = 260 + (i % 3) * 120
                inner.append(f'<rect x="{x}" y="{620-bh}" width="{bw}" height="{bh}" fill="#5B6B7C" stroke="#3A4653" stroke-width="5"/>')
                for wy in range(0, bh - 60, 70):
                    for wx in range(20, bw - 40, 60):
                        inner.append(f'<rect x="{x+wx}" y="{620-bh+30+wy}" width="30" height="34" fill="#F6C945" opacity="0.75"/>')
            inner.append(f'<rect x="0" y="620" width="1600" height="280" fill="#4A4E57"/>')
            inner.append(f'<path d="M 0 750 L 1600 750" stroke="#F3EAD6" stroke-width="14" stroke-dasharray="60 50"/>')
            inner.append(f'<rect x="1180" y="470" width="320" height="160" rx="10" fill="#EFE6D4" stroke="#1B1B1F" stroke-width="6"/>')
            inner.append(text(1340, 535, "WILDWECHSEL", size=30, fill="#18B7B0"))
            inner.append(text(1340, 585, "FM 88.8", size=30, fill="#6D3FA4"))
        elif name == "retro-couch-room":
            inner.append(f'<rect x="0" y="620" width="1600" height="280" fill="#8A5A3A"/>')
            inner.append(f'<rect x="120" y="430" width="900" height="330" rx="40" fill="#C47A4A" stroke="#7A3F22" stroke-width="10"/>')
            inner.append(f'<rect x="180" y="470" width="780" height="140" rx="30" fill="#D98A5A"/>')
            inner.append(f'<rect x="1080" y="300" width="380" height="300" rx="20" fill="#E8DCC8" stroke="#7A5A3A" stroke-width="8"/>')
            inner.append(f'<circle cx="1270" cy="430" r="90" fill="#F6C945" opacity="0.5"/>')
            inner.append(f'<rect x="1120" y="650" width="320" height="120" rx="12" fill="#3A2A1E"/>')
            for i in range(5):
                inner.append(f'<rect x="{130+i*70}" y="{700-i*18}" width="60" height="120" fill="#1B1B1F" stroke="#000" stroke-width="3"/>')
        elif name == "night-skyline":
            for i in range(18):
                x = i * 95
                bh = 120 + ((i * 37) % 380)
                inner.append(f'<rect x="{x}" y="{820-bh}" width="80" height="{bh}" fill="#1E2A44" stroke="#0E1526" stroke-width="3"/>')
                for j in range(0, bh - 40, 46):
                    inner.append(f'<rect x="{x+14}" y="{820-bh+20+j}" width="12" height="16" fill="#F6C945" opacity="0.8"/>')
            inner.append(f'<circle cx="1320" cy="180" r="90" fill="#EFE6D4" opacity="0.9"/>')
            inner.append(f'<rect x="0" y="820" width="1600" height="80" fill="#0B1220"/>')
        elif name == "forest":
            for i in range(16):
                x = 40 + i * 100
                inner.append(f'<path d="M {x} 760 L {x+50} 480 L {x+100} 760 Z" fill="#3E6B3A" stroke="#244A22" stroke-width="4"/>')
                inner.append(f'<path d="M {x+20} 640 L {x+50} 420 L {x+80} 640 Z" fill="#4E7F48"/>')
            inner.append(f'<rect x="0" y="740" width="1600" height="160" fill="#6B8F4E"/>')
            inner.append(f'<path d="M 0 800 Q 400 740 800 800 T 1600 800" stroke="#8FB56B" stroke-width="30" fill="none"/>')
        inner.append(f'<rect x="0" y="0" width="1600" height="70" fill="#000" opacity="0.25"/>')
        inner.append(text(40, 48, f"RALLE BACKGROUND - {title}", size=30, fill="#FFFFFF", anchor="start"))
        write(f"backgrounds/{name}.svg", svg(w, h, "".join(inner)))
        rasterize(ASSETS / f"backgrounds/{name}.svg")


def write_manifest() -> None:
    entries = []
    for path in sorted(ASSETS.rglob("*")):
        if not path.is_file() or path.name == "manifest.json":
            continue
        entries.append({
            "path": str(path.relative_to(ASSETS)),
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    manifest = {
        "character": "ralle",
        "version": SPEC.get("schema_version", "1.0.0"),
        "generator": "tools/ralle_library.py",
        "files": entries,
    }
    (ASSETS / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    build_reference()
    build_expressions()
    build_visemes()
    build_poses()
    build_outfits()
    build_alter_egos()
    build_backgrounds()
    write_manifest()
    print("Ralle library generated in", ASSETS)


if __name__ == "__main__":
    main()
