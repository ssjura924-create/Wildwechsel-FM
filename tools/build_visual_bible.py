#!/usr/bin/env python3
"""Build the binding Ralle / living-room reference boards and storyboard."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/ralle/reference/visual-bible-v1"
TMP = Path(tempfile.mkdtemp(prefix="wwfm-bible-"))
FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PAPER = (238, 228, 205)
INK = (31, 25, 20)
RED = (180, 52, 34)


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT if bold else FONT_REG, size)


def ff(*args: str) -> None:
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def frame(video: Path, seconds: float, name: str) -> Path:
    path = TMP / f"{name}.png"
    ff("-ss", str(seconds), "-i", str(video), "-frames:v", "1", str(path))
    return path


def fit(path: Path, size: tuple[int, int]) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im.thumbnail(size, Image.LANCZOS)
    return im


def paste_fit(canvas: Image.Image, path: Path, box: tuple[int, int, int, int]) -> None:
    x, y, w, h = box
    im = fit(path, (w, h))
    canvas.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))


def sheet(title: str, items: list[tuple[Path, str]], cols: int, cell: tuple[int, int], out: Path) -> None:
    cw, ch = cell
    rows = (len(items) + cols - 1) // cols
    top = 90
    canvas = Image.new("RGB", (cols * cw, top + rows * ch + 30), PAPER)
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 24), title, font=font(34), fill=INK)
    draw.line((28, 70, canvas.width - 28, 70), fill=INK, width=3)
    for i, (path, label) in enumerate(items):
        x = (i % cols) * cw
        y = top + (i // cols) * ch
        draw.rectangle((x + 12, y + 8, x + cw - 12, y + ch - 34), outline=INK, width=3)
        paste_fit(canvas, path, (x + 20, y + 16, cw - 40, ch - 66))
        draw.text((x + 18, y + ch - 30), label, font=font(19), fill=INK)
    canvas.save(out, quality=92)


def build_character() -> None:
    video = ROOT / "01_Original_Master/Original_Ralle_Wohnzimmer.mp4"
    times = [0.0, 1.5, 3.0, 4.5, 6.0, 7.5]
    items = [(frame(video, t, f"char-{i}"), f"Original {t:.1f}s") for i, t in enumerate(times)]
    sheet(
        "RALLE · REALISTISCHE ORIGINALREFERENZ",
        items,
        3,
        (440, 330),
        OUT / "01_ralle-real-reference.jpg",
    )


def build_apartment() -> None:
    video = ROOT / "01_Original_Master/Original_Ralle_Wohnzimmer.mp4"
    wide = frame(video, 0.0, "wide")
    img = Image.open(wide).convert("RGB")
    # Crop details from the 910x512 original.
    crops = {
        "Fenster / Key Light": (0, 0, 320, 300),
        "Couch / orange Velours": (0, 190, 360, 512),
        "TV / Furnier + Rückseite": (640, 0, 910, 512),
        "Regal / Platten + Poster": (400, 0, 720, 270),
        "Tisch / Requisiten": (520, 340, 910, 512),
        "Boden / warmes Licht": (260, 380, 760, 512),
    }
    items = [(wide, "Weitwinkel · 0.0 s")]
    for name, box in crops.items():
        p = TMP / (name.split()[0].lower() + ".jpg")
        img.crop(box).save(p, quality=95)
        items.append((p, name))
    sheet(
        "WOHNUNG · VERBINDLICHE RAUM- UND MATERIALREFERENZ",
        items,
        3,
        (440, 330),
        OUT / "02_wohnung-reference.jpg",
    )


def build_palette() -> None:
    video = ROOT / "01_Original_Master/Original_Ralle_Wohnzimmer.mp4"
    frame_path = frame(video, 0.0, "palette")
    img = Image.open(frame_path).convert("RGB")
    swatches = [
        ("#e9d7b8", "Fenster-Highlight"),
        ("#b08958", "Fell / Holz"),
        ("#804120", "Couch Orange"),
        ("#633e25", "Couch-Schatten"),
        ("#2f343c", "Anzug-Schatten"),
        ("#110705", "Ink / Tiefe"),
        ("#2e5f82", "Anzug Blau (Nutz)"),
        ("#d8a33a", "Streifen Gelb (Nutz)"),
        ("#c0326b", "Cartoon Pink"),
        ("#2a6f9e", "TV Kaltblau"),
        ("#f4c96e", "TV-Warmkontrast"),
        ("#1f4f8b", "Cartoon Blau"),
    ]
    canvas = Image.new("RGB", (1500, 820), PAPER)
    draw = ImageDraw.Draw(canvas)
    draw.text((30, 24), "LICHT & FARBE · AUS DEM ORIGINALMASTER", font=font(34), fill=INK)
    draw.line((30, 70, 1470, 70), fill=INK, width=3)
    preview = fit(frame_path, (820, 480))
    canvas.paste(preview, (30, 100))
    draw.rectangle((30, 100, 30 + preview.width, 100 + preview.height), outline=INK, width=3)
    draw.text((40, 600), "Key: warmes Fensterlicht links · TV: kühles Blau rechts · Schatten: warmbraun", font=font(18, False), fill=INK)
    draw.text((40, 630), "Gemessene Palette + feste Nutzfarben; keine neuen Farben erfinden.", font=font(18, False), fill=INK)
    x0, y0, sw, sh = 900, 100, 260, 78
    for i, (hex_value, label) in enumerate(swatches):
        c = tuple(int(hex_value[j : j + 2], 16) for j in (1, 3, 5))
        x = x0 + (i % 2) * (sw + 18)
        y = y0 + (i // 2) * (sh + 24)
        draw.rectangle((x, y, x + sw, y + sh), fill=c, outline=INK, width=2)
        lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        fg = (255, 255, 255) if lum < 110 else INK
        draw.text((x + 8, y + 7), hex_value, font=font(16), fill=fg)
        draw.text((x + 8, y + 32), label, font=font(14, False), fill=fg)
    canvas.save(OUT / "03_licht-farbpalette.jpg", quality=94)


def build_floorplan() -> None:
    canvas = Image.new("RGB", (1400, 900), PAPER)
    d = ImageDraw.Draw(canvas)
    d.text((34, 24), "GRUNDRISS · TV GEGENÜBER DER ORANGEFARBENEN COUCH", font=font(32), fill=INK)
    d.line((34, 72, 1366, 72), fill=INK, width=3)
    room = (140, 130, 1260, 790)
    d.rectangle(room, outline=INK, width=5)
    # window on north wall
    d.rectangle((520, 122, 860, 150), fill=(244, 201, 118), outline=INK, width=4)
    d.text((590, 158), "FENSTER · KEY LIGHT", font=font(18), fill=INK)
    # couch on west side, facing east
    d.rounded_rectangle((190, 280, 420, 650), radius=28, fill=(170, 77, 39), outline=INK, width=5)
    d.text((228, 420), "COUCH", font=font(28), fill=(255, 244, 224))
    d.text((222, 462), "orange Velours", font=font(18, False), fill=(255, 244, 224))
    # TV on east wall, facing west
    d.rectangle((1010, 260, 1180, 600), fill=(75, 47, 30), outline=INK, width=5)
    d.rectangle((1030, 300, 1160, 500), fill=(25, 28, 34), outline=INK, width=4)
    d.text((1040, 520), "TV", font=font(30), fill=(255, 244, 224))
    d.text((1000, 560), "gegenüber", font=font(18, False), fill=(255, 244, 224))
    # sight line
    d.line((420, 465, 1010, 430), fill=RED, width=5)
    d.polygon([(1010, 430), (985, 418), (985, 442)], fill=RED)
    d.text((600, 390), "Blickachse Ralle → TV", font=font(20), fill=RED)
    # camera
    d.polygon([(150, 785), (105, 705), (195, 705)], outline=INK, fill=(80, 80, 80))
    d.text((70, 805), "KAMERA · Süden, leicht westlich · feste 35-mm-Achse", font=font(17), fill=INK)
    d.line((150, 785, 150, 725), fill=INK, width=4)
    # warm light arrows
    for x in (580, 680, 780):
        d.line((x, 160, x - 60, 280), fill=(210, 150, 50), width=3)
        d.polygon([(x - 60, 280), (x - 68, 264), (x - 50, 268)], fill=(210, 150, 50))
    d.text((300, 720), "Regel: Couch West · TV Ost · Fenster Nord · Kamera Südwest", font=font(18, False), fill=INK)
    canvas.save(OUT / "04_grundriss-tv-couch.jpg", quality=94)


def build_cartoon() -> None:
    items = [
        (ROOT / "assets/ralle/source/01_Cartoon_Original.jpg", "Freigegebene 90er-Referenz · 01"),
        (ROOT / "assets/ralle/source/06_Cartoon_Couchszene.jpg", "Freigegebene Couchszene · 06"),
        (ROOT / "assets/ralle/source/02_Cartoon_Ansichten_Posen.jpg", "Ansichten / Posen · 02"),
    ]
    sheet(
        "CARTOON-WELT · FREIGEGEBENE 90er-REFERENZ",
        items,
        3,
        (440, 390),
        OUT / "05_cartoon-90s-reference.jpg",
    )


def build_storyboard() -> None:
    original = ROOT / "01_Original_Master/Original_Ralle_Wohnzimmer.mp4"
    startle = ROOT / "productions/flow-free-ralle-startle/ralle-startle-2.1s.mp4"
    cartoon = ROOT / "output/wildwechsel-ralle-couch-episode-01-15s.mp4"
    intro = ROOT / "assets/intro/intro-9x16-v8-safe.mp4"
    outro = ROOT / "assets/intro/outro-9x16-v8-safe.mp4"
    tv_frame = frame(startle, 1.8, "sb3full")
    tv_insert = TMP / "sb3.jpg"
    Image.open(tv_frame).convert("RGB").crop((650, 0, 896, 512)).save(tv_insert, quality=95)
    items = [
        (frame(intro, 0.3, "sb0"), "00 · INTRO · vorhandene Wildwechsel-FM-Karte."),
        (frame(original, 0.0, "sb1"), "01 · REAL · Ralle sitzt; TV rechts, Couch links."),
        (frame(startle, 1.8, "sb2"), "02 · REAL · TV-Störung; Ralle schreckt zurück."),
        (tv_insert, "03 · INSERT · blaues TV-Licht; harter Match-Cut."),
        (frame(cartoon, 11.3, "sb4"), "04 · CARTOON · gleiche Störung, gezeichnet."),
        (frame(cartoon, 9.5, "sb5"), "05 · CARTOON · Ralle reagiert im 90er-Look."),
        (frame(cartoon, 10.3, "sb6"), "06 · CARTOON · kurzer Lacher; keine Blitze."),
        (frame(outro, 0.4, "sb7"), "07 · ABSPANN · vorhandene Outro-Karte."),
    ]
    cw, ch = 430, 350
    cols, rows = 4, 2
    canvas = Image.new("RGB", (cols * cw, 110 + rows * ch + 30), PAPER)
    d = ImageDraw.Draw(canvas)
    d.text((28, 22), "STORYBOARD · REAL → 90s CARTOON · V1", font=font(32), fill=INK)
    d.text((30, 64), "Match-Cut über die TV-Störung · keine Blitze · kein Morphing · keine neuen Figuren", font=font(17, False), fill=INK)
    d.line((28, 92, canvas.width - 28, 92), fill=INK, width=3)
    for i, (path, label) in enumerate(items):
        x = (i % cols) * cw
        y = 110 + (i // cols) * ch
        d.rectangle((x + 12, y + 8, x + cw - 12, y + ch - 42), outline=INK, width=3)
        paste_fit(canvas, path, (x + 20, y + 16, cw - 40, ch - 78))
        # marker arrow on the match-cut panel
        if i == 2:
            d.line((x + 30, y + 34, x + 120, y + 34), fill=RED, width=4)
            d.polygon([(x + 120, y + 34), (x + 108, y + 27), (x + 108, y + 41)], fill=RED)
            d.text((x + 30, y + 44), "CUT", font=font(18), fill=RED)
        d.text((x + 16, y + ch - 36), label, font=font(15, False), fill=INK)
    canvas.save(OUT / "06_storyboard-real-to-cartoon-v1.jpg", quality=94)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    build_character()
    build_apartment()
    build_palette()
    build_floorplan()
    build_cartoon()
    build_storyboard()
    print(OUT)


if __name__ == "__main__":
    main()
