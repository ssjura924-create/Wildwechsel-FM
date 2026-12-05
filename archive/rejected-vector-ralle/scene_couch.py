#!/usr/bin/env python3
"""15-second cartoon scene: Ralle watches TV on his couch and comments.

Renders every frame as vector SVG, rasterizes with rsvg-convert and encodes
with ffmpeg. Ralle is animated by the reusable rig in ralle_rig.py; the mouth
is driven by the automatic German viseme timeline from lipsync_de.py.

Only free/local tools are used.
"""
from __future__ import annotations

import argparse
import math
import random
import subprocess
import sys
import textwrap
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import ralle_rig as rig  # noqa: E402
from lipsync_de import build_timeline, viseme_at  # noqa: E402

W, H = 1920, 1080
FPS = 24
DURATION = 15.0
TAU = math.pi * 2

WALL1, WALL2 = "#F3D3A6", "#D18E58"
COUCH, COUCH_LIGHT, COUCH_DARK = "#C46A3A", "#E08A55", "#8A3F22"
WOOD, WOOD_LIGHT, WOOD_DARK = "#7A4A2A", "#A9713F", "#3A2012"
FLOOR, FLOOR_DARK = "#8A5A3A", "#6B432A"
RUG, RUG_DARK = "#B84A3A", "#8E3428"
CREAM = "#EFE6D4"
TEAL, PURPLE, YELLOW = rig.P["teal"], rig.P["purple"], rig.P["yellow"]

LINES = [
    "Ah, perfekt. Wieder eine Kochshow.",
    "Der Mann hat gerade Nudelwasser angebrannt.",
    "Und das nennen die Profiküche.",
    "Ich esse kalte Chips und fühle mich plötzlich sehr qualifiziert.",
    "Wildwechsel FM. Wir schauen zu, damit du es nicht musst.",
]

# ---------------------------------------------------------------- helpers


def _t(t: float) -> float:
    return t


def _stripes() -> str:
    out = []
    for x in range(0, W, 70):
        out.append(f'<rect x="{x}" y="0" width="26" height="860" fill="#8A4A2A" opacity="0.055"/>')
    return "".join(out)


def _window(t: float) -> str:
    out = ['<g>']
    out.append('<rect x="110" y="110" width="360" height="390" rx="16" fill="#3A2A1E"/>')
    out.append('<rect x="124" y="124" width="332" height="362" rx="10" fill="url(#sky)"/>')
    out.append('<circle cx="352" cy="218" r="48" fill="#FFE7A8" opacity="0.9"/>')
    for x, w, h in [(140, 44, 110), (188, 30, 160), (222, 54, 130), (280, 38, 190),
                    (322, 48, 150), (374, 34, 120), (412, 30, 170)]:
        out.append(f'<rect x="{x}" y="{486-h}" width="{w}" height="{h}" fill="#4A3A5A" opacity="0.8"/>')
    out.append('<rect x="110" y="110" width="360" height="390" rx="16" fill="none" stroke="#6B432A" stroke-width="14"/>')
    out.append('<line x1="290" y1="124" x2="290" y2="486" stroke="#6B432A" stroke-width="10"/>')
    out.append('<line x1="124" y1="300" x2="456" y2="300" stroke="#6B432A" stroke-width="10"/>')
    out.append('<path d="M 92 88 C 132 180 82 320 122 520 L 92 520 Z" fill="#8A3B2E"/>')
    out.append('<path d="M 488 88 C 448 180 498 320 458 520 L 488 520 Z" fill="#8A3B2E"/>')
    out.append('</g>')
    return "".join(out)


def _posters(t: float) -> str:
    out = ['<g transform="rotate(-3 670 260)">']
    out.append(f'<rect x="560" y="110" width="220" height="300" rx="8" fill="{TEAL}" stroke="{rig.INK}" stroke-width="6"/>')
    out.append(f'<circle cx="670" cy="232" r="62" fill="{rig.P["fur_grey"]}" stroke="{rig.INK}" stroke-width="5"/>')
    out.append(f'<path d="M 622 192 L 602 150 L 642 166 Z" fill="{rig.P["fur_dark"]}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<path d="M 718 192 L 738 150 L 698 166 Z" fill="{rig.P["fur_dark"]}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<path d="M 620 226 Q 670 206 720 226 Q 700 252 670 247 Q 640 252 620 226 Z" fill="{rig.P["mask"]}"/>')
    out.append('<circle cx="648" cy="227" r="8" fill="#fff"/><circle cx="692" cy="227" r="8" fill="#fff"/>')
    out.append(f'<ellipse cx="670" cy="260" rx="28" ry="18" fill="{CREAM}"/>')
    out.append(f'<path d="M 662 252 L 678 252 L 670 264 Z" fill="{rig.INK}"/>')
    out.append(f'<text x="670" y="330" font-family="DejaVu Sans" font-size="28" font-weight="bold" fill="#fff" text-anchor="middle">RALLE</text>')
    out.append(f'<text x="670" y="358" font-family="DejaVu Sans" font-size="13" font-weight="bold" fill="#fff" text-anchor="middle">WILDWECHSEL FM</text>')
    out.append('</g>')
    out.append('<g transform="rotate(4 910 220)">')
    out.append(f'<rect x="820" y="90" width="180" height="260" rx="8" fill="{PURPLE}" stroke="{rig.INK}" stroke-width="6"/>')
    out.append(f'<circle cx="910" cy="168" r="52" fill="{YELLOW}" stroke="{rig.INK}" stroke-width="5"/>')
    out.append(f'<circle cx="910" cy="168" r="18" fill="{PURPLE}"/>')
    out.append(f'<text x="910" y="262" font-family="DejaVu Sans" font-size="24" font-weight="bold" fill="#fff" text-anchor="middle">RADIO</text>')
    out.append(f'<text x="910" y="300" font-family="DejaVu Sans" font-size="34" font-weight="bold" fill="{YELLOW}" text-anchor="middle">88.8</text>')
    out.append('</g>')
    return "".join(out)


def _shelf(t: float) -> str:
    out = [f'<rect x="1080" y="300" width="430" height="18" rx="6" fill="{WOOD}" stroke="{WOOD_DARK}" stroke-width="4"/>']
    out.append(f'<rect x="1100" y="318" width="12" height="42" fill="{WOOD_DARK}"/>')
    out.append(f'<rect x="1470" y="318" width="12" height="42" fill="{WOOD_DARK}"/>')
    for i in range(6):
        x = 1110 + i * 54
        out.append(f'<circle cx="{x}" cy="252" r="34" fill="#1B1B1F" stroke="#111" stroke-width="3"/>')
        out.append(f'<circle cx="{x}" cy="252" r="12" fill="{YELLOW}"/>')
        out.append(f'<circle cx="{x}" cy="252" r="4" fill="#1B1B1F"/>')
    out.append(f'<rect x="1400" y="220" width="120" height="80" rx="10" fill="#3A3A42" stroke="{rig.INK}" stroke-width="4"/>')
    out.append('<circle cx="1428" cy="262" r="17" fill="#1B1B1F" stroke="#111" stroke-width="3"/>')
    out.append('<circle cx="1492" cy="262" r="17" fill="#1B1B1F" stroke="#111" stroke-width="3"/>')
    out.append(f'<rect x="1444" y="236" width="32" height="10" rx="3" fill="{TEAL}"/>')
    out.append(f'<rect x="1430" y="286" width="60" height="6" rx="3" fill="#6B6B72"/>')
    return "".join(out)


def _lava(t: float) -> str:
    b1 = 10 * math.sin(t * 0.9)
    b2 = 8 * math.cos(t * 1.2)
    return (
        '<g transform="translate(1615,330)">'
        '<ellipse cx="0" cy="160" rx="56" ry="14" fill="#000" opacity="0.18"/>'
        f'<path d="M -42 145 L -30 30 L 30 30 L 42 145 Z" fill="#2A2A30" stroke="{rig.INK}" stroke-width="4"/>'
        f'<path d="M -30 30 C -42 -2 -30 -44 0 -54 C 30 -44 42 -2 30 30 Z" fill="{YELLOW}" opacity="0.28" stroke="{CREAM}" stroke-width="3"/>'
        f'<circle cx="-10" cy="{4+b1}" r="13" fill="#E86A8A" opacity="0.85"/>'
        f'<circle cx="12" cy="{-22+b2}" r="10" fill="{TEAL}" opacity="0.85"/>'
        f'<circle cx="-2" cy="{-42-b1}" r="7" fill="{YELLOW}" opacity="0.9"/>'
        '</g>'
    )


def _plant(t: float) -> str:
    sway = 2 * math.sin(t * 0.7)
    return (
        '<g transform="translate(1800,360)">'
        f'<ellipse cx="0" cy="150" rx="60" ry="12" fill="#000" opacity="0.16"/>'
        f'<path d="M -38 145 L 38 145 L 27 62 L -27 62 Z" fill="#B85A30" stroke="{WOOD_DARK}" stroke-width="4"/>'
        f'<path d="M 0 62 C -58 -10 -48 -96 -8 -138 C 2 -78 2 -18 0 62" fill="#4E7F48" stroke="#2E552C" stroke-width="3"/>'
        f'<path d="M 0 62 C 52 -6 62 -80 28 -124 C 12 -72 6 -18 0 62" fill="#5E9454" stroke="#2E552C" stroke-width="3" transform="rotate({sway} 0 62)"/>'
        f'<path d="M 0 62 C -20 -30 -4 -90 20 -110" fill="none" stroke="#2E552C" stroke-width="4"/>'
        '</g>'
    )


def bg_svg(t: float) -> str:
    parts = [
        '<defs>'
        f'<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{WALL1}"/><stop offset="1" stop-color="{WALL2}"/></linearGradient>'
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5B4A8A"/><stop offset="0.55" stop-color="#E9785A"/><stop offset="1" stop-color="#F6C945"/></linearGradient>'
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="url(#wall)"/>',
        _stripes(),
        _window(t),
        _posters(t),
        _shelf(t),
        _lava(t),
        _plant(t),
        f'<rect x="0" y="860" width="{W}" height="220" fill="{FLOOR}"/>',
    ]
    for y in range(860, 1080, 38):
        parts.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{FLOOR_DARK}" stroke-width="3" opacity="0.45"/>')
    for x in range(0, W, 160):
        parts.append(f'<line x1="{x}" y1="860" x2="{x+40}" y2="1080" stroke="{FLOOR_DARK}" stroke-width="3" opacity="0.28"/>')
    parts.append(f'<rect x="210" y="845" width="1140" height="215" rx="85" fill="{RUG}" stroke="{CREAM}" stroke-width="10"/>')
    parts.append(f'<rect x="252" y="878" width="1056" height="150" rx="65" fill="none" stroke="{COUCH_LIGHT}" stroke-width="6" opacity="0.65"/>')
    parts.append(f'<path d="M 300 958 Q 520 900 720 958 T 1140 958" fill="none" stroke="{CREAM}" stroke-width="4" opacity="0.45"/>')
    parts.append('<ellipse cx="720" cy="930" rx="530" ry="42" fill="#000" opacity="0.22"/>')
    parts.append('<ellipse cx="1550" cy="930" rx="270" ry="32" fill="#000" opacity="0.22"/>')
    return "".join(parts)


def couch_back_svg(t: float) -> str:
    out = [f'<rect x="220" y="320" width="980" height="340" rx="60" fill="{COUCH}" stroke="{WOOD_DARK}" stroke-width="8"/>']
    out.append(f'<rect x="246" y="346" width="928" height="288" rx="50" fill="{COUCH_LIGHT}" opacity="0.42"/>')
    out.append(f'<path d="M 252 352 Q 710 300 1168 352" fill="none" stroke="{COUCH_LIGHT}" stroke-width="9" opacity="0.9"/>')
    for row in range(3):
        for col in range(5):
            x = 330 + col * 175
            y = 430 + row * 68
            out.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{COUCH_DARK}" opacity="0.65"/>')
            out.append(f'<path d="M {x-9} {y} L {x+9} {y}" stroke="{COUCH_DARK}" stroke-width="2" opacity="0.5"/>')
    return "".join(out)


def couch_seat_svg() -> str:
    return (
        f'<rect x="240" y="620" width="940" height="112" rx="42" fill="{COUCH_LIGHT}" stroke="{WOOD_DARK}" stroke-width="8"/>'
        f'<line x1="550" y1="630" x2="550" y2="724" stroke="{COUCH_DARK}" stroke-width="5" opacity="0.55"/>'
        f'<line x1="870" y1="630" x2="870" y2="724" stroke="{COUCH_DARK}" stroke-width="5" opacity="0.55"/>'
        f'<path d="M 270 640 Q 710 610 1150 640" fill="none" stroke="#F0A06A" stroke-width="7" opacity="0.5"/>'
    )


def couch_front_svg() -> str:
    out = [f'<rect x="230" y="710" width="960" height="62" rx="24" fill="{COUCH_DARK}" stroke="{WOOD_DARK}" stroke-width="8"/>']
    out.append(f'<rect x="190" y="520" width="142" height="242" rx="46" fill="{COUCH}" stroke="{WOOD_DARK}" stroke-width="8"/>')
    out.append(f'<rect x="1088" y="520" width="142" height="242" rx="46" fill="{COUCH}" stroke="{WOOD_DARK}" stroke-width="8"/>')
    out.append(f'<rect x="212" y="546" width="98" height="188" rx="36" fill="{COUCH_LIGHT}" opacity="0.45"/>')
    out.append(f'<rect x="1110" y="546" width="98" height="188" rx="36" fill="{COUCH_LIGHT}" opacity="0.45"/>')
    out.append(f'<path d="M 1080 558 Q 1168 538 1214 602 L 1204 724 Q 1140 700 1080 724 Z" fill="{CREAM}" stroke="#B89A6A" stroke-width="5"/>')
    for y in (602, 642, 682):
        out.append(f'<path d="M 1098 {y} L 1204 {y}" stroke="{TEAL}" stroke-width="6" opacity="0.7"/>')
    return "".join(out)


def side_table_svg(t: float) -> str:
    out = [f'<rect x="1060" y="742" width="190" height="20" rx="8" fill="{WOOD_LIGHT}" stroke="{WOOD_DARK}" stroke-width="4"/>']
    out.append(f'<rect x="1078" y="762" width="14" height="150" fill="{WOOD}" stroke="{WOOD_DARK}" stroke-width="3"/>')
    out.append(f'<rect x="1218" y="762" width="14" height="150" fill="{WOOD}" stroke="{WOOD_DARK}" stroke-width="3"/>')
    # chips bowl
    out.append(f'<path d="M 1088 742 Q 1112 700 1142 742 Z" fill="{CREAM}" stroke="{rig.INK}" stroke-width="4"/>')
    for i in range(5):
        x = 1098 + i * 9
        out.append(f'<path d="M {x} 736 L {x+8} 720 L {x+14} 738 Z" fill="#F2A93B" stroke="#C97A22" stroke-width="2"/>')
    # soda can
    out.append(f'<rect x="1160" y="690" width="34" height="54" rx="8" fill="{TEAL}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<rect x="1160" y="700" width="34" height="16" fill="{CREAM}"/>')
    out.append(f'<text x="1177" y="713" font-family="DejaVu Sans" font-size="11" font-weight="bold" fill="{PURPLE}" text-anchor="middle">WF</text>')
    out.append(f'<ellipse cx="1177" cy="690" rx="17" ry="5" fill="#C9CDD2" stroke="{rig.INK}" stroke-width="2"/>')
    # mug
    out.append(f'<rect x="1200" y="704" width="30" height="38" rx="6" fill="{CREAM}" stroke="{rig.INK}" stroke-width="3"/>')
    out.append(f'<path d="M 1230 712 Q 1246 720 1230 732" fill="none" stroke="{rig.INK}" stroke-width="4"/>')
    return "".join(out)


# --------------------------------------------------------------------- TV

def tv_program(t: float) -> str:
    if t < 5.8:
        return "cooking"
    if t < 10.2:
        return "soap"
    if t < 13.6:
        return "quiz"
    return "static"


def _tv_glow_color(prog: str) -> str:
    return {"cooking": YELLOW, "soap": "#E86A8A", "quiz": TEAL, "static": "#8B9099"}[prog]


def _tv_cooking(t: float) -> str:
    out = [f'<rect x="1360" y="340" width="380" height="300" fill="#E07A3F"/>']
    out.append(f'<rect x="1360" y="560" width="380" height="80" fill="{WOOD}"/>')
    out.append(f'<rect x="1360" y="552" width="380" height="12" fill="{WOOD_LIGHT}"/>')
    # chef
    out.append(f'<circle cx="1535" cy="446" r="34" fill="{CREAM}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<path d="M 1505 426 L 1494 380 L 1520 400 L 1535 364 L 1550 400 L 1576 380 L 1565 426 Z" fill="#fff" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<circle cx="1524" cy="446" r="4" fill="{rig.INK}"/><circle cx="1546" cy="446" r="4" fill="{rig.INK}"/>')
    out.append(f'<path d="M 1508 520 Q 1535 468 1562 520 L 1562 580 L 1508 580 Z" fill="#fff" stroke="{rig.INK}" stroke-width="4"/>')
    arm = 8 * math.sin(t * 6)
    out.append(f'<g transform="rotate({arm} 1562 500)"><path d="M 1562 500 L 1600 482" stroke="{CREAM}" stroke-width="14" stroke-linecap="round"/></g>')
    out.append(f'<ellipse cx="1612" cy="482" rx="32" ry="12" fill="#2A2A30" stroke="{rig.INK}" stroke-width="3"/>')
    out.append(f'<path d="M 1600 472 Q 1612 450 1624 472" stroke="#B9BEC6" stroke-width="3" fill="none" opacity="0.7"/>')
    # flames
    for i in range(4):
        h = 18 + 10 * abs(math.sin(t * 8 + i))
        x = 1596 + i * 10
        out.append(f'<path d="M {x} 500 Q {x+5} {500-h} {x+10} 500 Z" fill="#FFD24A" opacity="0.9"/>')
    # smoke
    for i in range(3):
        y = 450 - ((t * 40 + i * 22) % 90)
        out.append(f'<circle cx="{1612 + 8*math.sin(t*2+i)}" cy="{y}" r="{6+i*2}" fill="#D9D9D9" opacity="0.35"/>')
    out.append(f'<rect x="1360" y="600" width="380" height="40" fill="#000" opacity="0.62"/>')
    out.append(f'<text x="1550" y="628" font-family="DejaVu Sans" font-size="20" font-weight="bold" fill="#fff" text-anchor="middle">KOCHEN MIT KLAUS</text>')
    return "".join(out)


def _tv_soap(t: float) -> str:
    out = [f'<rect x="1360" y="340" width="380" height="300" fill="{PURPLE}"/>']
    out.append(f'<ellipse cx="1550" cy="520" rx="210" ry="120" fill="#E86A8A" opacity="0.22"/>')
    # two silhouettes
    for cx, flip in ((1470, 1), (1630, -1)):
        out.append(f'<g transform="translate({cx},0) scale({flip},1)">')
        out.append(f'<circle cx="0" cy="468" r="30" fill="#2A2035"/>')
        out.append(f'<path d="M -48 590 Q -46 510 0 500 Q 46 510 48 590 Z" fill="#2A2035"/>')
        out.append(f'<circle cx="12" cy="462" r="4" fill="#F6C945"/>')
        out.append('</g>')
    # hearts
    for i in range(5):
        x = 1500 + 28 * math.sin(t * 1.3 + i)
        y = 470 - ((t * 28 + i * 22) % 120)
        out.append(f'<path d="M {x} {y} C {x-10} {y-12} {x-22} {y+2} {x} {y+16} C {x+22} {y+2} {x+10} {y-12} {x} {y} Z" fill="#FF9DB5" opacity="0.8"/>')
    out.append(f'<rect x="1360" y="600" width="380" height="40" fill="#000" opacity="0.62"/>')
    out.append(f'<text x="1550" y="628" font-family="DejaVu Sans" font-size="20" font-weight="bold" fill="#fff" text-anchor="middle">HERZEN IN FLAMMEN</text>')
    return "".join(out)


def _tv_quiz(t: float) -> str:
    out = [f'<rect x="1360" y="340" width="380" height="300" fill="{TEAL}"/>']
    out.append(f'<circle cx="1550" cy="490" r="120" fill="{PURPLE}" opacity="0.35"/>')
    # trophy
    out.append(f'<path d="M 1508 430 L 1592 430 L 1582 500 Q 1550 526 1518 500 Z" fill="{YELLOW}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<path d="M 1508 440 Q 1476 444 1480 470 Q 1484 492 1512 492" fill="none" stroke="{YELLOW}" stroke-width="8"/>')
    out.append(f'<path d="M 1592 440 Q 1624 444 1620 470 Q 1616 492 1588 492" fill="none" stroke="{YELLOW}" stroke-width="8"/>')
    out.append(f'<rect x="1538" y="510" width="24" height="34" fill="{YELLOW}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<rect x="1518" y="544" width="64" height="18" rx="5" fill="{YELLOW}" stroke="{rig.INK}" stroke-width="4"/>')
    out.append(f'<text x="1550" y="484" font-family="DejaVu Sans" font-size="28" font-weight="bold" fill="{rig.INK}" text-anchor="middle">1</text>')
    # confetti
    rr = random.Random(7)
    for i in range(28):
        x = 1370 + rr.random() * 360
        y = 340 + ((t * 60 + rr.random() * 300) % 300)
        col = [YELLOW, "#E86A8A", CREAM, PURPLE][i % 4]
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="7" height="12" fill="{col}" opacity="0.85" transform="rotate({(t*120+i*30)%360} {x:.1f} {y:.1f})"/>')
    out.append(f'<rect x="1360" y="600" width="380" height="40" fill="#000" opacity="0.62"/>')
    out.append(f'<text x="1550" y="628" font-family="DejaVu Sans" font-size="20" font-weight="bold" fill="#fff" text-anchor="middle">PROFIKÜCHE - 1000 PUNKTE</text>')
    return "".join(out)


def _tv_static(t: float) -> str:
    out = [f'<rect x="1360" y="340" width="380" height="300" fill="#101018"/>']
    rr = random.Random(int(t * 12))
    for i in range(70):
        x = 1360 + rr.random() * 380
        y = 340 + rr.random() * 300
        w = 4 + rr.random() * 22
        h = 2 + rr.random() * 6
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#C9CDD2" opacity="{0.15+rr.random()*0.35:.2f}"/>')
    out.append(f'<circle cx="1550" cy="470" r="58" fill="{TEAL}" opacity="0.9"/>')
    out.append(f'<text x="1550" y="486" font-family="DejaVu Sans" font-size="42" font-weight="bold" fill="#fff" text-anchor="middle">WF</text>')
    out.append(f'<text x="1550" y="540" font-family="DejaVu Sans" font-size="18" font-weight="bold" fill="{CREAM}" text-anchor="middle">WILDWECHSEL FM</text>')
    out.append(f'<rect x="1360" y="600" width="380" height="40" fill="#000" opacity="0.62"/>')
    out.append(f'<text x="1550" y="628" font-family="DejaVu Sans" font-size="18" font-weight="bold" fill="#fff" text-anchor="middle">SENDEENDE</text>')
    return "".join(out)


def tv_svg(t: float) -> str:
    prog = tv_program(t)
    glow = _tv_glow_color(prog)
    content = {"cooking": _tv_cooking, "soap": _tv_soap, "quiz": _tv_quiz, "static": _tv_static}[prog](t)
    out = [
        '<defs>'
        f'<radialGradient id="tvglow"><stop offset="0" stop-color="{glow}" stop-opacity="0.55"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
        '<clipPath id="tvclip"><rect x="1360" y="340" width="380" height="300" rx="10"/></clipPath>'
        '</defs>',
        '<ellipse cx="1550" cy="500" rx="360" ry="270" fill="url(#tvglow)" opacity="0.45"/>',
        f'<line x1="1550" y1="300" x2="1470" y2="206" stroke="#2A2A30" stroke-width="8"/>',
        f'<line x1="1550" y1="300" x2="1630" y2="206" stroke="#2A2A30" stroke-width="8"/>',
        f'<circle cx="1470" cy="206" r="8" fill="{YELLOW}"/><circle cx="1630" cy="206" r="8" fill="{YELLOW}"/>',
        f'<rect x="1320" y="300" width="460" height="600" rx="24" fill="{WOOD}" stroke="{WOOD_DARK}" stroke-width="8"/>',
        f'<rect x="1342" y="322" width="416" height="336" rx="16" fill="#1B1B1F" stroke="{WOOD_DARK}" stroke-width="6"/>',
        '<g clip-path="url(#tvclip)">',
        content,
        '</g>',
        f'<rect x="1360" y="340" width="380" height="300" rx="10" fill="none" stroke="#0A0A0E" stroke-width="6"/>',
        # scanlines
        '<g opacity="0.12">',
    ]
    for y in range(342, 640, 4):
        out.append(f'<line x1="1360" y1="{y}" x2="1740" y2="{y}" stroke="#000" stroke-width="2"/>')
    out.append('</g>')
    out.append(f'<path d="M 1360 340 L 1490 340 L 1360 530 Z" fill="#fff" opacity="0.07"/>')
    out.append(f'<rect x="1360" y="680" width="380" height="100" rx="10" fill="#5A3420" stroke="{WOOD_DARK}" stroke-width="5"/>')
    out.append(f'<circle cx="1410" cy="730" r="18" fill="#2A2A30" stroke="#111" stroke-width="4"/>')
    out.append(f'<circle cx="1470" cy="730" r="18" fill="#2A2A30" stroke="#111" stroke-width="4"/>')
    out.append(f'<rect x="1520" y="705" width="180" height="50" rx="6" fill="#2A2A30"/>')
    for i in range(6):
        out.append(f'<line x1="{1532+i*26}" y1="712" x2="{1532+i*26}" y2="748" stroke="#55555C" stroke-width="5"/>')
    out.append(f'<rect x="1350" y="900" width="30" height="40" fill="{WOOD_DARK}"/>')
    out.append(f'<rect x="1720" y="900" width="30" height="40" fill="{WOOD_DARK}"/>')
    out.append(f'<rect x="1375" y="352" width="68" height="24" rx="6" fill="#7A2230"/>')
    out.append(f'<text x="1409" y="370" font-family="DejaVu Sans" font-size="15" font-weight="bold" fill="#fff" text-anchor="middle">LIVE</text>')
    return "".join(out)


# ------------------------------------------------------------------ state

def sample(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = rig.smooth((t - t0) / max(0.001, t1 - t0))
            if isinstance(v0, tuple):
                return tuple(rig.lerp(a, b, u) for a, b in zip(v0, v1))
            return rig.lerp(v0, v1, u)
    return keys[-1][1]


EXPR_KEYS = [
    (0.0, "neutral"), (1.0, "neutral"), (1.25, "skeptical"), (3.25, "skeptical"),
    (3.5, "surprised"), (5.7, "surprised"), (5.95, "deadpan"), (7.55, "deadpan"),
    (7.8, "smug"), (11.0, "smug"), (11.25, "amused"), (14.85, "amused"), (15.0, "neutral"),
]

LOOK_KEYS = [
    (0.0, (8, 8, 2)), (7.8, (8, 8, 2)), (8.05, (0, 0, 0)),
    (10.9, (0, 0, 0)), (11.2, (0, 0, 0)), (14.9, (0, 0, 0)), (15.0, (8, 8, 2)),
]

LEAN_KEYS = [
    (0.0, -1), (1.2, -1), (3.3, -1), (3.6, 3), (5.7, 3),
    (5.95, 0), (7.6, 0), (7.9, -3), (11.0, -3), (11.3, 0), (15.0, 0),
]

IDLE_L, IDLE_R = (-150, 85), (150, 60)
GK = [
    (0.0, IDLE_L, IDLE_R, "normal", "normal", "none"),
    (1.05, IDLE_L, IDLE_R, "normal", "normal", "none"),
    (1.35, (-150, 85), (205, -105), "normal", "normal", "none"),
    (2.9, (-150, 85), (205, -105), "normal", "normal", "none"),
    (3.2, (-150, 85), (255, -245), "normal", "point", "none"),
    (5.65, (-150, 85), (255, -245), "normal", "point", "none"),
    (5.9, (-215, -85), (215, -85), "up", "up", "none"),
    (7.55, (-215, -85), (215, -85), "up", "up", "none"),
    (7.8, (-150, 85), (80, -150), "normal", "normal", "none"),
    (8.2, (-150, 85), (80, -150), "normal", "normal", "none"),
    (8.5, (-90, -150), (80, -150), "normal", "normal", "chip"),
    (9.0, (-90, -150), (80, -150), "normal", "normal", "chip"),
    (9.3, (-150, 85), (80, -150), "normal", "normal", "none"),
    (10.9, (-150, 85), (80, -150), "normal", "normal", "none"),
    (11.2, (-150, 85), (120, -250), "normal", "point", "none"),
    (14.0, (-150, 85), (120, -250), "normal", "point", "none"),
    (14.25, (-150, 85), (180, -110), "normal", "thumb", "none"),
    (14.8, (-150, 85), (180, -110), "normal", "thumb", "none"),
    (15.0, IDLE_L, IDLE_R, "normal", "normal", "none"),
]


def expr_at(t: float) -> dict:
    for (t0, a), (t1, b) in zip(EXPR_KEYS, EXPR_KEYS[1:]):
        if t0 <= t <= t1:
            u = rig.smooth((t - t0) / max(0.001, t1 - t0))
            return rig.mix_expr(a, b, u)
    return dict(rig.EXPRESSIONS[EXPR_KEYS[-1][1]])


def gesture_at(t: float):
    if t <= GK[0][0]:
        return GK[0][1:]
    for k0, k1 in zip(GK, GK[1:]):
        if k0[0] <= t <= k1[0]:
            u = rig.smooth((t - k0[0]) / max(0.001, k1[0] - k0[0]))
            left = tuple(rig.lerp(a, b, u) for a, b in zip(k0[1], k1[1]))
            right = tuple(rig.lerp(a, b, u) for a, b in zip(k0[2], k1[2]))
            pick = k0 if u < 0.5 else k1
            return left, right, pick[3], pick[4], pick[5]
    return GK[-1][1:]


def blink_at(t: float) -> float:
    val = 0.0
    for b in (2.1, 4.4, 6.8, 9.6, 12.6, 14.4):
        d = abs(t - b)
        if d < 0.09:
            val = max(val, 1.0 - rig.smooth(d / 0.09))
    return val


def wink_at(t: float) -> float:
    d = abs(t - 14.35)
    if d < 0.20:
        return 1.0 - rig.smooth(d / 0.20)
    return 0.0


def state_at(t: float, timeline: dict) -> rig.RigState:
    e = expr_at(t)
    head_rot, look_x, look_y = sample(LOOK_KEYS, t)
    lean = sample(LEAN_KEYS, t)
    left, right, lk, rk, hold = gesture_at(t)
    cur, nxt, blend = viseme_at(timeline, t)
    mouth = rig.mix(rig.VISEMES[cur], rig.VISEMES[nxt], rig.smooth(blend))
    breath = 0.6 * math.sin(TAU * 0.26 * t)
    expr_name = "neutral"
    for (t0, name), (t1, _) in zip(EXPR_KEYS, EXPR_KEYS[1:]):
        if t0 <= t <= t1:
            expr_name = name if rig.smooth((t - t0) / max(0.001, t1 - t0)) < 0.5 else _
            break
    tail_amp = 0.85 + 0.30 * math.sin(TAU * 0.16 * t)
    if expr_name in ("surprised", "smug", "amused"):
        tail_amp += 0.35
    elif expr_name in ("deadpan", "annoyed"):
        tail_amp -= 0.30
    foot_r = 0.0
    if 6.1 <= t <= 11.0:
        foot_r = -7.0 * max(0.0, math.sin(TAU * 2.3 * (t - 6.1)))
    return rig.RigState(
        x=640, y=650, scale=0.92,
        body_rot=lean,
        breath=breath,
        head_rot=head_rot + 0.9 * math.sin(TAU * 0.30 * t),
        head_tilt=e["head_tilt"] + 1.2 * math.sin(TAU * 0.18 * t),
        head_y=1.5 * math.sin(TAU * 0.26 * t + 0.4),
        look_x=look_x + 1.5 * math.sin(TAU * 0.7 * t),
        look_y=look_y + 1.0 * math.cos(TAU * 0.5 * t),
        blink=blink_at(t),
        wink=wink_at(t),
        brow_raise=e["brow_raise"],
        brow_angle=e["brow_angle"],
        eye_open=e["eye_open"],
        smile=e["smile"],
        mouth=mouth,
        left_target=left,
        right_target=right,
        left_kind=lk,
        right_kind=rk,
        left_hold=hold,
        thigh_l=15, thigh_r=-15, knee_l=-15, knee_r=15,
        foot_r=foot_r,
        tail_phase=TAU * 1.15 * t,
        tail_amp=rig.clamp(tail_amp, 0.2, 1.6),
        remote=True,
    )


# --------------------------------------------------------------- overlays

def subtitle_svg(t: float, timeline: dict) -> str:
    for line in timeline["lines"]:
        if line["start"] - 0.05 <= t <= line["end"] + 0.05:
            alpha = min(1.0, (t - line["start"]) / 0.15, (line["end"] - t) / 0.15)
            alpha = rig.clamp(alpha, 0.0, 1.0)
            if alpha <= 0:
                return ""
            rows = textwrap.wrap(line["text"], width=44)
            if len(rows) > 2:
                rows = rows[:2]
            height = 74 if len(rows) == 1 else 122
            y0 = 1000 if len(rows) == 1 else 962
            out = [f'<g opacity="{alpha:.3f}">']
            out.append(f'<rect x="260" y="{y0}" width="1400" height="{height}" rx="18" fill="#101018" opacity="0.78" stroke="{TEAL}" stroke-width="3"/>')
            out.append(f'<rect x="260" y="{y0}" width="12" height="{height}" rx="6" fill="{TEAL}"/>')
            for i, row in enumerate(rows):
                y = y0 + 48 + i * 44
                out.append(f'<text x="960" y="{y}" font-family="DejaVu Sans" font-size="34" font-weight="bold" fill="#fff" text-anchor="middle">{row}</text>')
            out.append('</g>')
            return "".join(out)
    return ""


def dust_svg(t: float) -> str:
    out = ['<g opacity="0.5">']
    for i in range(18):
        x = 120 + (i * 101 + 40 * math.sin(t * 0.25 + i)) % 1700
        y = 160 + (i * 53 + 30 * math.cos(t * 0.22 + i * 1.7)) % 700
        r = 2 + (i % 3)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{CREAM}" opacity="0.35"/>')
    out.append('</g>')
    return "".join(out)


def vignette_svg() -> str:
    return (
        '<defs><radialGradient id="vig" cx="50%" cy="45%" r="72%">'
        '<stop offset="0.55" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity="0.45"/>'
        '</radialGradient>'
        '<radialGradient id="warm" cx="25%" cy="15%" r="70%">'
        f'<stop offset="0" stop-color="{YELLOW}" stop-opacity="0.16"/>'
        '<stop offset="1" stop-color="#000" stop-opacity="0"/>'
        '</radialGradient></defs>'
        f'<rect width="{W}" height="{H}" fill="url(#warm)"/>'
        f'<rect width="{W}" height="{H}" fill="url(#vig)"/>'
    )


def frame_svg(t: float, state: rig.RigState, timeline: dict) -> str:
    parts = [
        bg_svg(t),
        couch_back_svg(t),
        couch_seat_svg(),
        tv_svg(t),
        rig.rig_svg(state),
        couch_front_svg(),
        side_table_svg(t),
        dust_svg(t),
        vignette_svg(),
        subtitle_svg(t, timeline),
    ]
    return rig.svg_document(W, H, "".join(parts))


# ------------------------------------------------------------------ audio

def make_music(path: Path, duration: float = DURATION, sr: int = 22050) -> None:
    chords = [
        [261.63, 329.63, 392.00, 493.88],
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 329.63],
        [196.00, 246.94, 293.66, 349.23],
    ]
    n = int(sr * duration)
    frames = bytearray()
    for i in range(n):
        t = i / sr
        ci = int(t / 3.75) % 4
        local = t % 3.75
        env = min(1.0, local / 0.5) * min(1.0, (3.75 - local) / 0.7)
        val = 0.0
        for f in chords[ci]:
            val += math.sin(TAU * f * t) * 0.011
        val += math.sin(TAU * (chords[ci][0] / 2) * t) * 0.018
        beat = t % 0.75
        if beat < 0.12:
            val += math.sin(TAU * 55 * t) * 0.025 * (1 - beat / 0.12)
        val = max(-1.0, min(1.0, val * env))
        frames += int(val * 32767).to_bytes(2, "little", signed=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))


def make_tv_audio(path: Path, duration: float = DURATION, sr: int = 22050) -> None:
    rng = random.Random(11)
    n = int(sr * duration)
    low = 0.0
    frames = bytearray()
    for i in range(n):
        t = i / sr
        low = 0.985 * low + 0.015 * rng.uniform(-1.0, 1.0)
        val = low * 0.09
        for b in (5.8, 10.2, 13.6):
            d = t - b
            if 0 <= d < 0.14:
                val += math.sin(TAU * 880 * d) * 0.05 * (1 - d / 0.14)
        val = max(-1.0, min(1.0, val))
        frames += int(val * 32767).to_bytes(2, "little", signed=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))


def build_audio(timeline: dict, out_dir: Path) -> Path:
    voice = out_dir / "voice.wav"
    music = out_dir / "music.wav"
    tv = out_dir / "tv.wav"
    audio = out_dir / "audio.wav"
    make_music(music)
    make_tv_audio(tv)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(voice), "-i", str(music), "-i", str(tv),
        "-filter_complex",
        "[0:a]aresample=44100,volume=1.0[v];"
        "[1:a]aresample=44100,volume=0.55[m];"
        "[2:a]aresample=44100,volume=0.75[t];"
        "[v][m][t]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.90[a]",
        "-map", "[a]", "-t", str(timeline["duration"]), "-c:a", "pcm_s16le", str(audio),
    ], check=True)
    return audio


# ----------------------------------------------------------------- render

def render_one(idx: int, timeline: dict, frames_dir: Path) -> Path:
    t = idx / FPS
    state = state_at(t, timeline)
    svg = frame_svg(t, state, timeline)
    svg_path = frames_dir / f"frame_{idx:04d}.svg"
    png_path = frames_dir / f"frame_{idx:04d}.png"
    svg_path.write_text(svg, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-o", str(png_path), str(svg_path)], check=True)
    svg_path.unlink(missing_ok=True)
    return png_path


def render_frames(timeline: dict, out_dir: Path, workers: int = 8) -> Path:
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("frame_*.png"):
        old.unlink()
    total = int(round(timeline["duration"] * FPS))
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(render_one, i, timeline, frames_dir): i for i in range(total)}
        for fut in as_completed(futures):
            fut.result()
            done += 1
            if done % 40 == 0 or done == total:
                print(f"  frames {done}/{total}")
    return frames_dir


def encode(frames_dir: Path, audio: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(FPS), "-i", str(frames_dir / "frame_%04d.png"),
        "-i", str(audio),
        "-vf", "fade=t=in:st=0:d=0.25,fade=t=out:st=14.7:d=0.3",
        "-af", "afade=t=in:st=0:d=0.2,afade=t=out:st=14.7:d=0.3",
        "-c:v", "libx264", "-crf", "20", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", str(DURATION), "-movflags", "+faststart", str(output),
    ], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="output/couch", type=Path)
    ap.add_argument("--output", default="output/wildwechsel-ralle-couch-15s.mp4", type=Path)
    ap.add_argument("--frame", type=float, default=None, help="Render one preview frame at time T")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--skip-audio", action="store_true")
    args = ap.parse_args()
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    timeline = build_timeline(LINES, out_dir, intro=1.1, total=DURATION)
    if args.frame is not None:
        t = args.frame
        state = state_at(t, timeline)
        svg = frame_svg(t, state, timeline)
        svg_path = out_dir / f"preview_{t:.2f}.svg"
        png_path = out_dir / f"preview_{t:.2f}.png"
        svg_path.write_text(svg, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-o", str(png_path), str(svg_path)], check=True)
        print(png_path)
        return

    audio = out_dir / "voice.wav"
    if not args.skip_audio:
        audio = build_audio(timeline, out_dir)
    frames_dir = render_frames(timeline, out_dir, args.workers)
    encode(frames_dir, audio, args.output.resolve())
    print("wrote", args.output.resolve())


if __name__ == "__main__":
    main()
