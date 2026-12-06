"""Reusable 2D cutout rig built from the approved Ralle drawings.

The rig is deliberately asset-only: every pixel comes from the locked pose,
expression and mouth sheets. It exposes head, both arms, both legs and the
tail as independent layers with pivots, plus a viseme mouth overlay.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .config import ASSETS
from .errors import InvalidAssetError

RIG_DIR = ASSETS / "rig2d"
PARTS = ("body", "arm-left", "arm-right", "leg-left", "leg-right", "tail")
HEADS = ("neutral", "angry", "skeptical", "laugh", "surprised", "smug", "sly", "sad", "thinking")
MOUTHS = ("rest", "a", "e", "i", "o", "u", "m", "f", "l")


@dataclass
class RigPose:
    head: str = "smug"
    head_angle: float = 0.0
    head_x: float = 0.0
    head_y: float = 0.0
    arm_left: float = 0.0
    arm_right: float = 0.0
    leg_left: float = 0.0
    leg_right: float = 0.0
    tail: float = 0.0
    body_angle: float = 0.0
    body_x: float = 0.0
    body_y: float = 0.0
    mouth: str | None = None
    mouth_width: float | None = None
    blink: float = 0.0
    head_scale: float = 1.0
    squash: float = 1.0


def _smooth(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * _smooth(t)


def _rotate(image: Image.Image, angle: float, pivot: tuple[float, float]) -> Image.Image:
    if abs(angle) < 0.01:
        return image
    return image.rotate(angle, resample=Image.Resampling.BICUBIC, center=pivot, expand=False)


def _translate(image: Image.Image, dx: float, dy: float) -> Image.Image:
    if abs(dx) < 0.01 and abs(dy) < 0.01:
        return image
    out = Image.new("RGBA", image.size)
    out.alpha_composite(image, (round(dx), round(dy)))
    return out


@dataclass
class Rig2D:
    directory: Path = RIG_DIR
    canvas: tuple[int, int] = (720, 1000)
    meta: dict = field(default_factory=dict)
    parts: dict[str, Image.Image] = field(default_factory=dict)
    heads: dict[str, Image.Image] = field(default_factory=dict)
    mouths: dict[str, Image.Image] = field(default_factory=dict)

    @classmethod
    def load(cls, directory: str | Path = RIG_DIR) -> "Rig2D":
        directory = Path(directory)
        config = directory / "rig.json"
        if not config.is_file():
            raise InvalidAssetError(f"rig.json missing: {config}; run tools/build_rig2d.py")
        meta = json.loads(config.read_text(encoding="utf-8"))
        canvas = tuple(meta.get("canvas", (720, 1000)))
        parts: dict[str, Image.Image] = {}
        for name in PARTS:
            path = directory / f"{name}.png"
            if not path.is_file():
                raise InvalidAssetError(f"rig part missing: {path}")
            parts[name] = Image.open(path).convert("RGBA")
        heads = {}
        for name in HEADS:
            path = directory / f"head-{name}.png"
            if path.is_file():
                heads[name] = Image.open(path).convert("RGBA")
        mouths = {}
        for name in MOUTHS:
            path = directory / f"mouth-{name}.png"
            if path.is_file():
                mouths[name] = Image.open(path).convert("RGBA")
        return cls(directory, canvas, meta, parts, heads, mouths)

    @property
    def pivots(self) -> dict[str, tuple[float, float]]:
        return {name: tuple(value) for name, value in self.meta.get("pivots", {}).items()}

    def _mouth(self, head: Image.Image, name: str | None, width_frac: float | None = None) -> Image.Image:
        """Draw a viseme on the approved muzzle without changing the drawing."""
        if not name:
            return head
        box = head.getbbox()
        if not box:
            return head
        hx0, hy0, hx1, hy1 = box
        w, h = hx1 - hx0, hy1 - hy0
        cx, cy = round(hx0 + w * .695), round(hy0 + h * .745)
        prx, pry = round(w * .100), round(h * .060)
        out = head.copy()
        patch = out.crop((cx - prx, cy - pry, cx + prx, cy + pry)).filter(ImageFilter.GaussianBlur(5.0))
        mask = Image.new("L", (2 * prx, 2 * pry), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 2 * prx - 1, 2 * pry - 1), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(3.0))
        out.paste(patch, (cx - prx, cy - pry), mask)

        d = ImageDraw.Draw(out, "RGBA")
        ink = (38, 22, 24, 255)
        dark = (48, 18, 24, 255)
        tongue = (188, 58, 66, 255)
        teeth = (246, 233, 201, 255)
        key = name.upper()
        if key in {"M", "F", "L", "REST"}:
            d.arc((cx - round(w * .030), cy - round(h * .010),
                   cx + round(w * .030), cy + round(h * .013)),
                  start=12, end=168, fill=ink, width=max(3, round(w * .0038)))
            d.arc((cx - round(w * .032), cy + round(h * .005),
                   cx + round(w * .032), cy + round(h * .020)),
                  start=18, end=162, fill=(120, 74, 62, 150), width=2)
            return out

        specs = {"A": (.058, .036), "E": (.056, .030), "I": (.050, .023),
                 "O": (.041, .038), "U": (.035, .032)}
        rx = round(w * specs.get(key, (.052, .030))[0])
        ry = round(h * specs.get(key, (.052, .030))[1])
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=dark, outline=ink,
                  width=max(3, round(w * .0038)))
        d.ellipse((cx - round(rx * .58), cy + round(ry * .02),
                   cx + round(rx * .58), cy + round(ry * .88)), fill=tongue)
        if key in {"A", "E", "I"}:
            d.rectangle((cx - round(rx * .62), cy - round(ry * .58),
                         cx + round(rx * .62), cy - round(ry * .28)), fill=teeth)
        if key in {"O", "U"}:
            d.ellipse((cx - round(rx * .42), cy - round(ry * .48),
                       cx + round(rx * .42), cy + round(ry * .08)), fill=(30, 12, 18, 255))
        d.arc((cx - round(rx * .88), cy + round(ry * .05),
               cx + round(rx * .88), cy + round(ry * 1.22)),
              start=22, end=158, fill=(120, 74, 62, 190), width=2)
        return out

    def _blink(self, head: Image.Image, amount: float) -> Image.Image:
        """Close the drawn eyes for a blink without repainting the face.

        Eye whites are found as bright, low-saturation islands in the approved
        head layer. A blurred skin patch is sampled just below each eye, then a
        single ink lid is drawn. ``amount=0`` leaves the drawing untouched.
        """
        amount = max(0.0, min(1.0, amount))
        if amount < 0.02:
            return head
        import cv2
        import numpy as np

        arr = np.asarray(head)
        rgb = arr[:, :, :3]
        alpha = arr[:, :, 3]
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        mask = ((hsv[:, :, 1] < 75) & (hsv[:, :, 2] > 145) & (alpha > 180)).astype(np.uint8) * 255
        count, labels, stats, centroids = cv2.connectedComponentsWithStats(mask)
        hx0, hy0, hx1, hy1 = head.getbbox() or (0, 0, head.width, head.height)
        hw, hh = hx1 - hx0, hy1 - hy0
        eyes: list[tuple[int, int, int, int, int]] = []
        for i in range(1, count):
            x, y, w, h, area = stats[i]
            cx, cy = centroids[i]
            if not (350 <= area <= 5000 and 18 <= w <= 90 and 12 <= h <= 80):
                continue
            if not (hx0 + .28 * hw < cx < hx0 + .82 * hw and hy0 + .25 * hh < cy < hy0 + .72 * hh):
                continue
            eyes.append((i, int(x), int(y), int(w), int(h)))
        eyes.sort(key=lambda b: b[1])
        if len(eyes) > 2:
            eyes = sorted(sorted(eyes, key=lambda b: b[3] * b[4], reverse=True)[:2],
                          key=lambda b: b[1])
        skin_mask = ((hsv[:, :, 0] >= 5) & (hsv[:, :, 0] <= 30) &
                     (hsv[:, :, 1] >= 55) & (hsv[:, :, 1] <= 180) &
                     (hsv[:, :, 2] >= 150) & (alpha > 200))
        skin_pixels = rgb[skin_mask]
        skin = (tuple(int(v) for v in np.median(skin_pixels, axis=0))
                if len(skin_pixels) else (214, 184, 148))
        out = head.copy()
        for label, x, y, w, h in eyes:
            eye_mask = Image.fromarray(((labels == label) * 255).astype("uint8"), "L")
            eye_mask = eye_mask.filter(ImageFilter.MaxFilter(5))
            skin_layer = Image.new("RGBA", head.size, (*skin, int(255 * amount)))
            out = Image.composite(skin_layer, out, eye_mask)
            d = ImageDraw.Draw(out, "RGBA")
            d.arc((x, y + round(h * .25), x + w, y + h + round(h * .20)),
                  start=8, end=172, fill=(38, 22, 24, int(255 * amount)),
                  width=max(3, round(hw * .0045)))
        return out

    def render(self, pose: RigPose) -> Image.Image:
        pivots = self.pivots
        head = self.heads.get(pose.head) or self.heads.get("smug") or next(iter(self.heads.values()))
        head = self._blink(head, pose.blink)
        head = self._mouth(head, pose.mouth, pose.mouth_width)
        if abs(pose.head_scale - 1.0) > 0.001:
            box = head.getbbox()
            if box:
                cut = head.crop(box)
                cut = cut.resize((max(1, round(cut.width * pose.head_scale)), cut.height),
                                 Image.Resampling.LANCZOS)
                head = Image.new("RGBA", head.size)
                head.alpha_composite(cut, (box[0], box[1] + (box[3] - box[1] - cut.height) // 2))

        layer = Image.new("RGBA", self.canvas)
        for name in ("tail", "leg-left", "leg-right", "body", "arm-left", "arm-right"):
            image = self.parts[name]
            angle = {
                "tail": pose.tail,
                "leg-left": pose.leg_left,
                "leg-right": pose.leg_right,
                "arm-left": pose.arm_left,
                "arm-right": pose.arm_right,
                "body": 0.0,
            }[name]
            if abs(angle) > 0.01:
                image = _rotate(image, angle, pivots.get(name, (self.canvas[0] / 2, self.canvas[1] / 2)))
            layer.alpha_composite(image)

        head = _rotate(head, pose.head_angle, pivots.get("head", (360, 360)))
        head = _translate(head, pose.head_x, pose.head_y)
        layer.alpha_composite(head)

        if abs(pose.body_angle) > 0.01 or pose.body_x or pose.body_y:
            root = (self.canvas[0] * .5, self.canvas[1] * .88)
            layer = _rotate(layer, pose.body_angle, root)
            layer = _translate(layer, pose.body_x, pose.body_y)
        if abs(pose.squash - 1.0) > 0.001:
            box = layer.getbbox()
            if box:
                cropped = layer.crop(box)
                h = max(1, round(cropped.height * pose.squash))
                cropped = cropped.resize((cropped.width, h), Image.Resampling.LANCZOS)
                layer = Image.new("RGBA", self.canvas)
                layer.alpha_composite(cropped, (box[0], box[3] - h))
        return layer

    def walk_pose(self, phase: float, speed: float = 1.0) -> RigPose:
        swing = math.sin(phase) * 26.0 * speed
        counter = math.sin(phase + math.pi) * 18.0 * speed
        return RigPose(
            head="smug",
            head_angle=2.0 * math.sin(phase * 2.0),
            head_y=2.0 * abs(math.sin(phase)),
            arm_left=-counter * .45,
            arm_right=-swing * .45,
            leg_left=swing,
            leg_right=-swing,
            tail=9.0 * math.sin(phase * .5),
            body_angle=1.8 * math.sin(phase),
            body_y=-4.0 * abs(math.sin(phase)),
        )

    def talking_pose(self, phase: float, viseme: str | None = None,
                     gesture: float = 0.0, blink: float = 0.0) -> RigPose:
        weight = math.sin(phase * .42)
        return RigPose(
            head="smug",
            head_angle=2.1 * math.sin(phase * .74) + 1.1 * math.sin(phase * 1.31),
            head_x=3.5 * math.sin(phase * .47),
            head_y=1.8 * math.sin(phase * 1.7),
            arm_left=-10.0 - gesture * 30.0 + 4.0 * math.sin(phase * .9),
            arm_right=8.0 + gesture * 24.0 - 3.0 * math.sin(phase * .8 + 1.2),
            leg_left=2.0 * weight,
            leg_right=-2.0 * weight,
            tail=8.0 * math.sin(phase * .65),
            body_angle=1.8 * math.sin(phase * .42),
            body_x=2.5 * weight,
            body_y=-2.0 + 2.0 * math.sin(phase * .8),
            mouth=viseme,
            blink=blink,
            squash=1.0 + .006 * math.sin(phase * .9),
        )

    def idle_pose(self, phase: float, blink: float = 0.0) -> RigPose:
        """Weight shift, breath and tail sway for a held shot."""
        weight = math.sin(phase * .45)
        return RigPose(
            head="smug",
            head_angle=1.2 * math.sin(phase * .5),
            head_x=2.0 * weight,
            arm_left=-7.0 + 3.0 * math.sin(phase * .7),
            arm_right=6.0 - 3.0 * math.sin(phase * .7 + .8),
            leg_left=1.0 * weight,
            leg_right=-1.0 * weight,
            tail=9.0 * math.sin(phase * .55),
            body_angle=1.4 * math.sin(phase * .4),
            body_x=3.0 * weight,
            body_y=-1.5 + 1.5 * math.sin(phase * .8),
            blink=blink,
        )


@lru_cache(maxsize=1)
def load_rig() -> Rig2D:
    return Rig2D.load()
