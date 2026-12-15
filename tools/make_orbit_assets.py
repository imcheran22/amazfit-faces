"""Draws every image of the "Apex Orbit" watch face for the Amazfit GTR 3 (454 x 454, round) and a preview.

All artwork is original and drawn here: digits from the Inter typeface (SIL Open Font License), simple vector icons.
Run: python3 make_orbit_assets.py <project dir>
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE = 454
C = SIZE // 2
FONT_DIR = Path("/usr/share/fonts/opentype/inter")

ACCENT = (46, 204, 160, 255)       # mint green: the step ring, weekday
WHITE = (245, 247, 250, 255)
MUTED = (150, 158, 170, 255)
TRACK = (38, 44, 52, 255)
AOD = (120, 126, 136, 255)          # dim grey for the always-on screen

# Layout shared by the generator and watchface/index.js (keep in step).
TIME_DIGIT = (86, 112)              # w, h of one time digit image
COLON_W = 30
TIME_Y = 168
SMALL_DIGIT = (22, 34)
DATA_Y_ICON = 300
DATA_Y_VALUE = 334
COLUMNS = (112, 227, 342)
RING_R = 212
RING_W = 12
RING_START, RING_END = -135, 135


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


def glyph(text: str, f: ImageFont.FreeTypeFont, box: tuple, color, *, baseline_frac=0.86) -> Image.Image:
    """One glyph centred horizontally in a fixed box, on a shared baseline, so digits line up whatever their width."""
    w, h = box
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, h * baseline_frac), text, font=f, fill=color, anchor="ls")
    return im


def heart_icon(size: int, color) -> Image.Image:
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = s * 0.27
    d.ellipse((s * 0.08, s * 0.12, s * 0.08 + 2 * r, s * 0.12 + 2 * r), fill=color)
    d.ellipse((s * 0.92 - 2 * r, s * 0.12, s * 0.92, s * 0.12 + 2 * r), fill=color)
    d.polygon([(s * 0.1, s * 0.42), (s * 0.9, s * 0.42), (s * 0.5, s * 0.9)], fill=color)
    return im.resize((size, size), Image.LANCZOS)


def steps_icon(size: int, color) -> Image.Image:
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # two footprints: a sole and a heel each, offset
    for ox, oy in ((0.08, 0.30), (0.52, 0.05)):
        d.ellipse((s * (ox + 0.02), s * oy, s * (ox + 0.36), s * (oy + 0.42)), fill=color)
        d.ellipse((s * (ox + 0.08), s * (oy + 0.47), s * (ox + 0.30), s * (oy + 0.64)), fill=color)
    return im.resize((size, size), Image.LANCZOS)


def battery_icon(size: int, color) -> Image.Image:
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = int(s * 0.08)
    d.rounded_rectangle((s * 0.06, s * 0.26, s * 0.84, s * 0.74), radius=s * 0.1, outline=color, width=lw)
    d.rounded_rectangle((s * 0.86, s * 0.40, s * 0.96, s * 0.60), radius=s * 0.03, fill=color)
    d.rounded_rectangle((s * 0.17, s * 0.37, s * 0.56, s * 0.63), radius=s * 0.04, fill=color)
    return im.resize((size, size), Image.LANCZOS)


def background() -> Image.Image:
    """Black dial with a soft centre glow and twelve hour marks inside the ring. The ring itself is drawn by widgets."""
    s = SIZE * 2
    im = Image.new("RGBA", (s, s), (0, 0, 0, 255))
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(60, 0, -1):
        r = s * 0.5 * i / 60
        a = int(26 * (1 - i / 60) ** 1.6)
        gd.ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=(20, 60, 56, a))
    im = Image.alpha_composite(im, glow)
    d = ImageDraw.Draw(im)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        inner, outer = (RING_R - 26) * 2, (RING_R - 14) * 2
        width = 6 if h % 3 == 0 else 3
        col = (90, 98, 110, 255) if h % 3 == 0 else (55, 62, 72, 255)
        if h in (3, 6, 9):
            continue  # six: the ring's gap; three and nine: they would touch the time digits
        d.line(
            (s / 2 + inner * math.cos(ang), s / 2 + inner * math.sin(ang),
             s / 2 + outer * math.cos(ang), s / 2 + outer * math.sin(ang)),
            fill=col, width=width,
        )
    return im.resize((SIZE, SIZE), Image.LANCZOS)


def main(project: Path) -> None:
    out = project / "assets" / "gtr-3" / "images"
    for sub in ("bg", "time", "time_aod", "num", "week", "icon"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    background().save(out / "bg" / "bg.png")

    big = font("InterDisplay-SemiBold.otf", 136)
    for i in range(10):
        glyph(str(i), big, TIME_DIGIT, WHITE).save(out / "time" / f"{i}.png")
        glyph(str(i), big, TIME_DIGIT, AOD).save(out / "time_aod" / f"{i}.png")
    glyph(":", big, (COLON_W, TIME_DIGIT[1]), ACCENT, baseline_frac=0.80).save(out / "time" / "colon.png")
    glyph(":", big, (COLON_W, TIME_DIGIT[1]), AOD, baseline_frac=0.80).save(out / "time_aod" / "colon.png")

    small = font("Inter-SemiBold.otf", 30)
    for i in range(10):
        glyph(str(i), small, SMALL_DIGIT, WHITE).save(out / "num" / f"{i}.png")
    glyph("%", small, (28, SMALL_DIGIT[1]), MUTED).save(out / "num" / "percent.png")
    glyph(".", small, (12, SMALL_DIGIT[1]), MUTED).save(out / "num" / "dot.png")
    glyph("–", small, (40, SMALL_DIGIT[1]), MUTED).save(out / "num" / "none.png")

    label = font("Inter-Bold.otf", 26)
    for i, name in enumerate(["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"], start=1):
        glyph(name, label, (72, SMALL_DIGIT[1]), ACCENT).save(out / "week" / f"{i}.png")

    heart_icon(26, (240, 98, 112, 255)).save(out / "icon" / "heart.png")
    steps_icon(26, ACCENT).save(out / "icon" / "steps.png")
    battery_icon(28, MUTED).save(out / "icon" / "battery.png")

    preview(out).save(out / "preview.png")
    previews = project.parent / "previews"
    previews.mkdir(exist_ok=True)
    preview(out).save(previews / f"{project.name}.png")
    preview(out, aod=True).save(previews / f"{project.name}-aod.png")


def paste(base: Image.Image, im: Image.Image, x: int, y: int) -> None:
    base.alpha_composite(im, (int(x), int(y)))


def number(base, out: Path, text: str, cx: int, y: int, unit: str | None = None) -> None:
    parts = [Image.open(out / "num" / f"{ch}.png") for ch in text]
    if unit:
        parts.append(Image.open(out / "num" / unit))
    w = sum(p.width for p in parts)
    x = cx - w / 2
    for p in parts:
        paste(base, p, x, y)
        x += p.width


def preview(out: Path, aod: bool = False) -> Image.Image:
    """A rendering with sample readings (10:08, Mon 15, 62 bpm, 7620 steps, 53 %), for review before install."""
    base = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255))
    folder = "time_aod" if aod else "time"
    if not aod:
        paste(base, Image.open(out / "bg" / "bg.png"), 0, 0)
        # ring track and progress, as the ARC and ARC_PROGRESS widgets will draw them (0 deg = twelve o'clock, clockwise)
        s = 4
        ring = Image.new("RGBA", (SIZE * s, SIZE * s), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        box = (C * s - RING_R * s, C * s - RING_R * s, C * s + RING_R * s, C * s + RING_R * s)
        rd.arc(box, RING_START - 90, RING_END - 90, fill=TRACK, width=RING_W * s)
        done = RING_START + (RING_END - RING_START) * 0.762
        rd.arc(box, RING_START - 90, done - 90, fill=ACCENT, width=RING_W * s)
        paste(base, ring.resize((SIZE, SIZE), Image.LANCZOS), 0, 0)
    digits = "1008"
    total = 4 * TIME_DIGIT[0] + COLON_W
    x = (SIZE - total) // 2
    for i, ch in enumerate(digits):
        paste(base, Image.open(out / folder / f"{ch}.png"), x, TIME_Y)
        x += TIME_DIGIT[0]
        if i == 1:
            paste(base, Image.open(out / folder / "colon.png"), x, TIME_Y)
            x += COLON_W
    # weekday and day of month above the time
    week = Image.open(out / "week" / "1.png")
    paste(base, week, C - week.width - 4, 120)
    number(base, out, "15", C + 4 + SMALL_DIGIT[0], 120)
    if not aod:
        for cx, icon, value, unit in (
            (COLUMNS[0], "heart.png", "62", None),
            (COLUMNS[1], "steps.png", "7620", None),
            (COLUMNS[2], "battery.png", "53", "percent.png"),
        ):
            ic = Image.open(out / "icon" / icon)
            paste(base, ic, cx - ic.width / 2, DATA_Y_ICON)
            number(base, out, value, cx, DATA_Y_VALUE, unit)
    # round mask, as on the watch
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE - 1, SIZE - 1), fill=255)
    round_ = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    round_.paste(base, (0, 0), mask)
    return round_


if __name__ == "__main__":
    main(Path(sys.argv[1]))
