"""A small kit that turns one face description into a Zepp OS 1.0 watch-face project for the Amazfit GTR 3
(454 x 454, round) and a preview drawn from the same description, so the preview shows what the watch draws.

A face is a list of widget specs (dicts). The kit writes:
  <slug>/assets/gtr-3/images/...   every image (digits, labels, icons, background)
  <slug>/watchface/index.js        a tiny interpreter plus the specs as JSON
  <slug>/app.json, <slug>/app.js
  previews/<slug>.png, previews/<slug>-aod.png

Angles follow Zepp OS arcs: 0 degrees at twelve o'clock, growing clockwise.
All artwork is drawn here (fonts: Inter, Fredoka, Barlow Condensed; all SIL Open Font License).
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SIZE = 454
C = SIZE // 2
ROOT = Path(__file__).resolve().parent.parent
FONTS = {
    "inter-bold": "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
    "inter-semibold": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "inter-display-semibold": "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf",
    "fredoka-bold": str(ROOT / "fonts" / "Fredoka-Bold.ttf"),
    "fredoka-semibold": str(ROOT / "fonts" / "Fredoka-SemiBold.ttf"),
    "barlow-semibold": str(ROOT / "fonts" / "BarlowCondensed-SemiBold.ttf"),
    "barlow-medium": str(ROOT / "fonts" / "BarlowCondensed-Medium.ttf"),
    # Fredoka variable: (file, weight 300-700, width 75-125)
    "fredoka-time": (str(ROOT / "fonts" / "Fredoka-Variable.ttf"), 620, 94),
    "fredoka-value": (str(ROOT / "fonts" / "Fredoka-Variable.ttf"), 480, 84),
    "fredoka-label": (str(ROOT / "fonts" / "Fredoka-Variable.ttf"), 640, 100),
    "rounded-xb": str(ROOT / "fonts" / "MPLUSRounded1c-ExtraBold.ttf"),
    "rounded-md": str(ROOT / "fonts" / "MPLUSRounded1c-Medium.ttf"),
}
WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

# Readings used only for the previews.
SAMPLE = {
    "time": "1008", "week": 1, "day": "15",
    "STEP": ("7620", 0.76), "CAL": ("412", 0.69), "BATTERY": ("53", 0.53), "HEART": ("72", None),
    "SPO2": ("97", None), "PAI_WEEKLY": ("64", 0.64), "WEATHER_CURRENT": ("23", None), "DISTANCE": ("5.4", None),
    "FAT_BURN": ("37", None), "SLEEP": ("7.5", None), "STAND": ("6", None), "WEATHER": (3, None),
}


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)


def dim(c, f=0.5):
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f), 255)


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    """A font by name; variable fonts are listed as (path, weight, width)."""
    spec = FONTS[name]
    if isinstance(spec, tuple):
        path, weight, width = spec
        f = ImageFont.truetype(path, size)
        f.set_variation_by_axes([weight, width])
    else:
        f = ImageFont.truetype(spec, size)
    f.apex_name = name
    return f


def scaled(f: ImageFont.FreeTypeFont, k: int) -> ImageFont.FreeTypeFont:
    """The same font (variation included) at k times the size."""
    return font(f.apex_name, f.size * k)


# --- glyph sets -----------------------------------------------------------------------------------------------------

def mix(a, b, t):
    """Colour a..b at t (0..1)."""
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def lighten(c, t=0.3):
    return mix(c, (255, 255, 255), t)


def darken(c, t=0.3):
    return mix(c, (0, 0, 0), t)


def vgradient(size, top, bottom, y0=0, y1=None):
    """An RGBA image filled top -> bottom between rows y0 and y1 (clamped outside)."""
    w, h = size
    y1 = h if y1 is None else y1
    col = Image.new("RGBA", (1, h))
    for y in range(h):
        t = min(1.0, max(0.0, (y - y0) / max(1, y1 - y0)))
        col.putpixel((0, y), rgba(mix(top, bottom, t)))
    return col.resize((w, h))


def glyph(text, f, box, color, *, baseline=0.86, outline: int = 0, top=None, shadow=0, bold=0, hscale=1.0,
          keyline=0, glow=None) -> Image.Image:
    """Text centred in a fixed box on a shared baseline, drawn at 4x and reduced.
    [top]: the colour at the top of the glyph, blending down to [color]. [shadow]: alpha of a soft drop shadow.
    [bold]: extra weight in pixels. [hscale]: horizontal squeeze (0.88 = 12 % narrower).
    [keyline]: an opaque black ring this many pixels wide around the glyph, so that where it overlaps another layer it
    cuts a clean gap: the "floating" stacked-digit look. With [outline], only the outline is drawn."""
    w, h = box
    s = 4
    big = scaled(f, s)
    cw = int(round(w * s / hscale))  # draw wide, then squeeze to the box

    def draw(stroke):
        m = Image.new("L", (cw, h * s), 0)
        dd = ImageDraw.Draw(m)
        tw = dd.textlength(text, font=big)
        dd.text(((cw - tw) / 2, h * s * baseline), text, font=big, fill=255, anchor="ls",
                stroke_width=int(round(stroke * s)), stroke_fill=255)
        return m.resize((w * s, h * s), Image.LANCZOS) if cw != w * s else m

    if outline:
        mask = ImageChops.subtract(draw(outline), draw(0))
    else:
        mask = draw(bold)
    cap_top = h * s * baseline - f.size * s * 0.74
    fill = vgradient(mask.size, top or color, color, int(cap_top), int(h * s * baseline))
    # Every layer keeps its full colour and fades only in alpha: blending the colour toward black as well (as
    # Image.composite with a transparent backdrop does) darkens anti-aliased edges twice and leaves a dark rim.
    def layer(rgb, alpha):
        im = Image.new("RGBA", mask.size, rgba(rgb))
        im.putalpha(alpha)
        return im

    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    if keyline:  # under the glow, so it cuts into layers beneath without drawing a dark ring of its own
        out.alpha_composite(layer((0, 0, 0), draw(bold + keyline)))
    if glow:  # (radius px, strength 0..1): a soft halo in the glyph's own colour, so its edge melts into the black
        radius, strength = glow
        halo = mask.filter(ImageFilter.GaussianBlur(radius * s)).point(lambda v: min(255, int(v * strength * 1.6)))
        out.alpha_composite(layer(color, halo))
    if shadow:
        sh = Image.new("L", mask.size, 0)
        sh.paste(mask, (0, int(2.5 * s)))
        sh = sh.filter(ImageFilter.GaussianBlur(3 * s)).point(lambda v: v * shadow // 255)
        out.alpha_composite(layer((0, 0, 0), sh))
    fill.putalpha(mask)
    out.alpha_composite(fill)
    return out.resize((w, h), Image.LANCZOS)


def fit_baseline(f, texts, box, *, pad=0.0, name="", hscale=1.0):
    """The baseline (as a fraction of the box height) that centres [texts] vertically in [box]; fails loudly when any of
    them would be cut off, so no digit is ever clipped on the watch."""
    w, h = box
    tops, bottoms = [], []
    for t in texts:
        l, tp, r, b = f.getbbox(t, anchor="ls")
        tops.append(tp)
        bottoms.append(b)
        probe = Image.new("L", (int(r - l) + 40, int(b - tp) + 40), 0)  # measure the ink, not the advance
        ImageDraw.Draw(probe).text((20, 20 - tp), t, font=f, fill=255, anchor="ls")
        ink = probe.getbbox()
        need = (ink[2] - ink[0]) * hscale + 2 * (pad - 0.5)
        if need > w:
            raise ValueError(f"{name}: '{t}' is {need:.0f}px wide with its margin, box is {w}px")
    asc, desc = -min(tops), max(bottoms)
    if asc + desc + 2 * pad > h:
        raise ValueError(f"{name}: glyphs need {asc + desc + 2 * pad:.0f}px of height, box is {h}px")
    return ((h - asc - desc) / 2 + asc) / h


class GlyphSet:
    """Digits 0-9 plus extra symbols, each a fixed-size image, in images/<name>/. The digits are measured and centred
    in the box (unless [baseline] is given), and the build stops if one does not fit."""

    def __init__(self, name, font_name, size, color, box, *, outline=0, extras=None, baseline=None, top=None, shadow=0,
                 bold=0, hscale=1.0, keyline=0, glow=None):
        self.name, self.font_name, self.size, self.color, self.box = name, font_name, size, color, box
        self.outline, self.baseline, self.top, self.shadow, self.bold = outline, baseline, top, shadow, bold
        self.hscale, self.keyline, self.glow = hscale, keyline, glow
        self.extras = extras or {}

    def write(self, images: Path):
        folder = images / self.name
        folder.mkdir(parents=True, exist_ok=True)
        f = font(self.font_name, self.size)
        extra = max(self.outline, self.bold) + max(self.keyline, (self.glow[0] * 1.5 if self.glow else 0)) + 1
        base = self.baseline or fit_baseline(f, [str(i) for i in range(10)], self.box, pad=extra, name=self.name,
                                             hscale=self.hscale)
        style = dict(baseline=base, outline=self.outline, shadow=self.shadow, bold=self.bold, hscale=self.hscale,
                     keyline=self.keyline, glow=self.glow)
        for i in range(10):
            glyph(str(i), f, self.box, self.color, top=self.top, **style).save(folder / f"{i}.png")
        for key, (text, width, color) in self.extras.items():
            top = self.top if not color or color == self.color else None
            glyph(text, f, (width, self.box[1]), color or self.color, top=top, **style).save(folder / f"{key}.png")

    def path(self, ch: str) -> str:
        return f"images/{self.name}/{ch}.png"


class LabelSet:
    """Seven weekday labels in images/<name>/1..7.png, measured and centred like the digits."""

    def __init__(self, name, font_name, size, color, box, *, bold=0):
        self.name, self.font_name, self.size, self.color, self.box, self.bold = name, font_name, size, color, box, bold

    def write(self, images: Path):
        folder = images / self.name
        folder.mkdir(parents=True, exist_ok=True)
        f = font(self.font_name, self.size)
        base = fit_baseline(f, WEEKDAYS, self.box, pad=self.bold + 1, name=self.name)
        for i, day in enumerate(WEEKDAYS, start=1):
            glyph(day, f, self.box, self.color, baseline=base, bold=self.bold).save(folder / f"{i}.png")


# --- icons (drawn at 4x, then reduced) ------------------------------------------------------------------------------

def _canvas(size):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), s


def _done(im, size, shade=False):
    """Reduce, with a light top-to-bottom shade so flat icons pick up some depth."""
    im = im.resize((size, size), Image.LANCZOS)
    if not shade:
        return im
    light = vgradient(im.size, (255, 255, 255), (0, 0, 0))
    lit = ImageChops.blend(im, Image.merge("RGBA", (*light.split()[:3], im.getchannel("A"))), 0.18)
    return lit


def icon_heart(size, color):
    im, d, s = _canvas(size)
    r = s * 0.25
    d.ellipse((s * 0.1, s * 0.16, s * 0.1 + 2 * r, s * 0.16 + 2 * r), fill=color)
    d.ellipse((s * 0.9 - 2 * r, s * 0.16, s * 0.9, s * 0.16 + 2 * r), fill=color)
    d.polygon([(s * 0.12, s * 0.46), (s * 0.88, s * 0.46), (s * 0.5, s * 0.88)], fill=color)
    return _done(im, size)


def icon_steps(size, color):
    im, d, s = _canvas(size)
    for ox, oy in ((0.08, 0.30), (0.52, 0.05)):
        d.ellipse((s * (ox + 0.02), s * oy, s * (ox + 0.36), s * (oy + 0.42)), fill=color)
        d.ellipse((s * (ox + 0.08), s * (oy + 0.47), s * (ox + 0.30), s * (oy + 0.64)), fill=color)
    return _done(im, size)


def icon_battery(size, color):
    im, d, s = _canvas(size)
    d.rounded_rectangle((s * 0.06, s * 0.27, s * 0.84, s * 0.73), radius=s * 0.1, outline=color, width=int(s * 0.08))
    d.rounded_rectangle((s * 0.86, s * 0.40, s * 0.96, s * 0.60), radius=s * 0.03, fill=color)
    d.rounded_rectangle((s * 0.17, s * 0.38, s * 0.56, s * 0.62), radius=s * 0.04, fill=color)
    return _done(im, size)


def icon_bolt(size, color):
    im, d, s = _canvas(size)
    d.polygon([(s * 0.58, s * 0.04), (s * 0.18, s * 0.56), (s * 0.46, s * 0.56), (s * 0.38, s * 0.96),
               (s * 0.82, s * 0.40), (s * 0.54, s * 0.40)], fill=color)
    return _done(im, size)


def icon_flame(size, color):
    im, d, s = _canvas(size)
    d.ellipse((s * 0.2, s * 0.38, s * 0.8, s * 0.96), fill=color)
    d.polygon([(s * 0.5, s * 0.02), (s * 0.78, s * 0.55), (s * 0.22, s * 0.55)], fill=color)
    d.ellipse((s * 0.38, s * 0.62, s * 0.62, s * 0.9), fill=(0, 0, 0, 0))
    return _done(im, size)


def icon_drop(size, color):
    im, d, s = _canvas(size)
    d.ellipse((s * 0.2, s * 0.36, s * 0.8, s * 0.96), fill=color)
    d.polygon([(s * 0.5, s * 0.02), (s * 0.79, s * 0.58), (s * 0.21, s * 0.58)], fill=color)
    return _done(im, size)


def icon_sun(size, color):
    im, d, s = _canvas(size)
    d.ellipse((s * 0.3, s * 0.3, s * 0.7, s * 0.7), fill=color)
    for k in range(8):
        a = math.radians(k * 45)
        d.line((s / 2 + s * 0.3 * math.cos(a), s / 2 + s * 0.3 * math.sin(a),
                s / 2 + s * 0.46 * math.cos(a), s / 2 + s * 0.46 * math.sin(a)), fill=color, width=int(s * 0.08))
    return _done(im, size)


def icon_route(size, color):
    im, d, s = _canvas(size)
    d.ellipse((s * 0.22, s * 0.04, s * 0.78, s * 0.6), fill=color)
    d.polygon([(s * 0.26, s * 0.42), (s * 0.74, s * 0.42), (s * 0.5, s * 0.96)], fill=color)
    d.ellipse((s * 0.38, s * 0.2, s * 0.62, s * 0.44), fill=(0, 0, 0, 0))
    return _done(im, size)


def icon_ice_cream(size, _color=None):
    im, d, s = _canvas(size)
    d.polygon([(s * 0.28, s * 0.46), (s * 0.72, s * 0.46), (s * 0.5, s * 0.98)], fill=(232, 170, 96, 255))
    for i in range(1, 4):
        d.line((s * (0.28 + 0.07 * i), s * 0.46, s * (0.5 + 0.03 * i), s * 0.9), fill=(196, 128, 64, 255), width=int(s * 0.025))
    d.ellipse((s * 0.2, s * 0.14, s * 0.8, s * 0.56), fill=(250, 160, 200, 255))
    d.ellipse((s * 0.36, s * 0.02, s * 0.64, s * 0.26), fill=(255, 200, 225, 255))
    d.ellipse((s * 0.47, s * 0.0, s * 0.57, s * 0.1), fill=(230, 50, 70, 255))
    return _done(im, size, shade=False)


def icon_watermelon(size, _color=None):
    im, d, s = _canvas(size)
    box = (s * 0.04, s * -0.3, s * 0.96, s * 0.84)
    d.pieslice(box, 20, 160, fill=(60, 170, 80, 255))
    inner = (s * 0.11, s * -0.23, s * 0.89, s * 0.77)
    d.pieslice(inner, 20, 160, fill=(245, 90, 100, 255))
    for x, y in ((0.36, 0.5), (0.5, 0.58), (0.64, 0.5), (0.43, 0.38), (0.57, 0.38)):
        d.ellipse((s * (x - 0.03), s * (y - 0.045), s * (x + 0.03), s * (y + 0.045)), fill=(30, 30, 30, 255))
    return _done(im, size, shade=False)


def icon_daisy(size, _color=None):
    im, d, s = _canvas(size)
    for k in range(10):
        a = math.radians(k * 36)
        cx, cy = s / 2 + s * 0.28 * math.cos(a), s / 2 + s * 0.28 * math.sin(a)
        d.ellipse((cx - s * 0.13, cy - s * 0.13, cx + s * 0.13, cy + s * 0.13), fill=(250, 250, 245, 255))
    d.ellipse((s * 0.33, s * 0.33, s * 0.67, s * 0.67), fill=(250, 200, 50, 255))
    return _done(im, size, shade=False)


def _stroke(d, pts, width, color):
    """A polyline with round joints and caps."""
    d.line(pts, fill=color, width=int(width), joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=color)


def icon_run(size, color):
    """A runner in front of a small stopwatch: active minutes."""
    im, d, s = _canvas(size)
    u = s / 100
    d.ellipse((58 * u, 30 * u, 98 * u, 70 * u), outline=color, width=int(8 * u))      # stopwatch
    d.rounded_rectangle((72 * u, 18 * u, 84 * u, 28 * u), radius=2 * u, fill=color)
    _stroke(d, [(78 * u, 50 * u), (78 * u, 40 * u)], 6 * u, color)
    _stroke(d, [(78 * u, 50 * u), (86 * u, 50 * u)], 6 * u, color)
    d.ellipse((30 * u, 10 * u, 48 * u, 28 * u), fill=color)                            # runner
    w = 11 * u
    _stroke(d, [(36 * u, 36 * u), (28 * u, 60 * u)], w, color)
    _stroke(d, [(28 * u, 60 * u), (44 * u, 74 * u), (40 * u, 94 * u)], w, color)
    _stroke(d, [(28 * u, 60 * u), (16 * u, 76 * u), (4 * u, 78 * u)], w, color)
    _stroke(d, [(36 * u, 38 * u), (50 * u, 52 * u), (60 * u, 50 * u)], w * 0.9, color)
    _stroke(d, [(34 * u, 40 * u), (18 * u, 44 * u), (10 * u, 54 * u)], w * 0.9, color)
    return _done(im, size)


def icon_sleep(size, color):
    """A crescent moon inside a dashed ring: sleep."""
    im, d, s = _canvas(size)
    u = s / 100
    for k in range(12):
        a0 = k * 30 + 6
        d.arc((6 * u, 6 * u, 94 * u, 94 * u), a0, a0 + 18, fill=color, width=int(8 * u))
    d.ellipse((26 * u, 24 * u, 74 * u, 72 * u), fill=color)
    d.ellipse((40 * u, 16 * u, 84 * u, 60 * u), fill=(0, 0, 0, 0))
    d.ellipse((66 * u, 66 * u, 74 * u, 74 * u), fill=color)
    return _done(im, size)


def icon_stand(size, color):
    """A standing figure with a raised arm beside an up arrow: stand hours."""
    im, d, s = _canvas(size)
    u = s / 100
    d.ellipse((24 * u, 4 * u, 46 * u, 26 * u), fill=color)
    w = 13 * u
    _stroke(d, [(35 * u, 36 * u), (35 * u, 64 * u)], w * 1.2, color)
    _stroke(d, [(35 * u, 64 * u), (24 * u, 94 * u)], w, color)
    _stroke(d, [(35 * u, 64 * u), (46 * u, 94 * u)], w, color)
    _stroke(d, [(35 * u, 38 * u), (18 * u, 58 * u)], w * 0.85, color)
    _stroke(d, [(35 * u, 38 * u), (52 * u, 22 * u)], w * 0.85, color)
    _stroke(d, [(78 * u, 92 * u), (78 * u, 30 * u)], 11 * u, color)
    d.polygon([(60 * u, 40 * u), (78 * u, 14 * u), (96 * u, 40 * u)], fill=color)
    return _done(im, size)


def icon_battery_badge(size, color):
    """A filled disc with a dark lightning bolt: battery."""
    im, d, s = _canvas(size)
    d.ellipse((0, 0, s - 1, s - 1), fill=color)
    u = s / 100
    d.polygon([(56 * u, 14 * u), (28 * u, 56 * u), (48 * u, 56 * u), (42 * u, 88 * u), (74 * u, 42 * u), (54 * u, 42 * u)],
              fill=(10, 30, 36, 255))
    return _done(im, size)


def icon_sun_spiky(size, color):
    """A sun with many short pointed rays."""
    im, d, s = _canvas(size)
    c = s / 2
    pts = []
    for k in range(32):
        a = math.radians(k * 360 / 32)
        r = s * (0.5 if k % 2 == 0 else 0.34)
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=color)
    d.ellipse((c - s * 0.3, c - s * 0.3, c + s * 0.3, c + s * 0.3), fill=color)
    return _done(im, size)


def icon_heart_round(size, color):
    """A plump heart, slightly turned."""
    im, d, s = _canvas(size)
    u = s / 100
    d.ellipse((6 * u, 14 * u, 54 * u, 62 * u), fill=color)
    d.ellipse((46 * u, 14 * u, 94 * u, 62 * u), fill=color)
    d.polygon([(9 * u, 50 * u), (91 * u, 50 * u), (50 * u, 92 * u)], fill=color)
    d.ellipse((30 * u, 40 * u, 70 * u, 80 * u), fill=color)
    return _done(im.rotate(-12, resample=Image.BICUBIC), size)


# Zepp OS weather codes (hmUI.data_type.WEATHER), grouped by what the icon shows.
WEATHER_GROUPS = {
    "sun": [3], "moon": [28], "cloud_moon": [26], "cloud": [0, 4, 25], "rain": [1, 5, 7, 27],
    "heavy_rain": [10, 18, 21, 24], "snow": [2, 6, 8, 9, 16], "sleet": [12, 19], "storm": [15, 20],
    "fog": [13, 14], "dust": [11, 17, 22, 23],
}
WEATHER_CODES = 29


def icon_weather(code, size):
    """The icon for one weather code: sun, moon, cloud, rain, snow, sleet, storm, fog or dust."""
    group = next((g for g, codes in WEATHER_GROUPS.items() if code in codes), "cloud")
    im, d, s = _canvas(size)
    u = s / 100
    SUN, MOON, CLOUD, RAIN, SNOW = (255, 216, 46, 255), (255, 232, 160, 255), (226, 232, 242, 255), (90, 170, 250, 255), (245, 248, 255, 255)

    def cloud(y0=30, c=CLOUD):
        d.ellipse((10 * u, (y0 + 18) * u, 46 * u, (y0 + 54) * u), fill=c)
        d.ellipse((30 * u, y0 * u, 76 * u, (y0 + 46) * u), fill=c)
        d.ellipse((58 * u, (y0 + 16) * u, 92 * u, (y0 + 50) * u), fill=c)
        d.rounded_rectangle((26 * u, (y0 + 30) * u, 76 * u, (y0 + 54) * u), radius=10 * u, fill=c)

    if group == "sun":
        return icon_sun_spiky(size, SUN)
    if group in ("moon", "cloud_moon"):
        d.ellipse((14 * u, 10 * u, 86 * u, 82 * u), fill=MOON)
        d.ellipse((36 * u, 0, 100 * u, 64 * u), fill=(0, 0, 0, 0))
        if group == "cloud_moon":
            cloud(42)
        return _done(im, size)
    if group == "fog":
        for k, y in enumerate((22, 42, 62, 82)):
            _stroke(d, [((12 + 8 * (k % 2)) * u, y * u), ((88 - 8 * (k % 2)) * u, y * u)], 10 * u, CLOUD)
        return _done(im, size)
    if group == "dust":
        for k, y in enumerate((26, 50, 74)):
            _stroke(d, [(10 * u, y * u), (60 * u, y * u)], 9 * u, (230, 190, 120, 255))
            d.ellipse((70 * u, (y - 6) * u, 82 * u, (y + 6) * u), fill=(230, 190, 120, 255))
        return _done(im, size)
    cloud(8 if group != "cloud" else 18)
    if group in ("rain", "heavy_rain", "sleet"):
        xs = (30, 52, 74) if group != "rain" else (36, 64)
        for x in xs:
            _stroke(d, [(x * u, 72 * u), ((x - 8) * u, 94 * u)], 8 * u, RAIN)
    if group in ("snow", "sleet"):
        for x in ((30, 62) if group == "sleet" else (28, 50, 72)):
            d.ellipse(((x - 6) * u, 78 * u, (x + 6) * u, 90 * u), fill=SNOW)
    if group == "storm":
        d.polygon([(54 * u, 60 * u), (34 * u, 84 * u), (50 * u, 84 * u), (42 * u, 100 * u), (70 * u, 74 * u),
                   (54 * u, 74 * u), (62 * u, 60 * u)], fill=SUN)
    return _done(im, size)


ICONS = {
    "run": icon_run, "sleep": icon_sleep, "stand": icon_stand, "battery_badge": icon_battery_badge,
    "sun_spiky": icon_sun_spiky, "heart_round": icon_heart_round,
    "heart": icon_heart, "steps": icon_steps, "battery": icon_battery, "bolt": icon_bolt, "flame": icon_flame,
    "drop": icon_drop, "sun": icon_sun, "route": icon_route, "icecream": icon_ice_cream,
    "watermelon": icon_watermelon, "daisy": icon_daisy,
}


# --- arcs ----------------------------------------------------------------------------------------------------------

def polar(angle, r, cx=C, cy=C):
    """Angle in degrees from twelve o'clock, clockwise."""
    a = math.radians(angle - 90)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def paint(segments=(), icons=(), *, cx=C, cy=C) -> Image.Image:
    """A 454 x 454 layer. [segments]: (a0, a1, radius, width, colour) arcs with round caps, drawn at 4x; the radius is
    the centre line. [icons]: (image, angle, radius) placed centred on that point."""
    s = 4
    layer = Image.new("RGBA", (SIZE * s, SIZE * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for a0, a1, r, width, color in segments:
        if a1 < a0:
            a0, a1 = a1, a0
        if a1 - a0 < 0.05:
            continue
        R, L = r * s, width * s
        X, Y = cx * s, cy * s
        outer = R + L / 2
        d.arc((X - outer, Y - outer, X + outer, Y + outer), a0 - 90, a1 - 90, fill=rgba(color), width=int(L))
        for a in (a0, a1):
            px, py = polar(a, R, X, Y)
            d.ellipse((px - L / 2, py - L / 2, px + L / 2, py + L / 2), fill=rgba(color))
    out = layer.resize((SIZE, SIZE), Image.LANCZOS)
    for im, angle, r in icons:
        px, py = polar(angle, r, cx, cy)
        out.alpha_composite(im, (int(round(px - im.width / 2)), int(round(py - im.height / 2))))
    return out


# --- the face --------------------------------------------------------------------------------------------------------

class Face:
    def __init__(self, slug, title, description, app_id, background, glyph_sets, label_sets, icons, widgets):
        """[icons]: name -> (icon kind, size, color). [background]: a function (ImageDraw-able Image) -> None."""
        self.slug, self.title, self.description, self.app_id = slug, title, description, app_id
        self.background, self.glyph_sets, self.label_sets, self.icons, self.widgets = (
            background, glyph_sets, label_sets, icons, widgets)

    @property
    def project(self) -> Path:
        return ROOT / self.slug

    def build(self):
        images = self.project / "assets" / "gtr-3" / "images"
        shutil.rmtree(images, ignore_errors=True)  # no stale images in the package
        images.mkdir(parents=True)
        bg = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255))
        self.background(bg)
        (images / "bg").mkdir(exist_ok=True)
        bg.save(images / "bg" / "bg.png")
        self.widgets = self._render_levels(images)
        for g in self.glyph_sets.values():
            g.write(images)
        for l in self.label_sets.values():
            l.write(images)
        (images / "icon").mkdir(exist_ok=True)
        for name, (kind, size, color) in self.icons.items():
            ICONS[kind](size, color).save(images / "icon" / f"{name}.png")
        self.preview(images).save(images / "preview.png")
        previews = ROOT / "previews"
        previews.mkdir(exist_ok=True)
        self.preview(images).save(previews / f"{self.slug}.png")
        self.preview(images, aod=True).save(previews / f"{self.slug}-aod.png")
        self._write_code()

    def _render_levels(self, images: Path):
        """LEVEL widgets carry a Python function frame(fraction) -> 454x454 RGBA image. Every frame is drawn, all are
        cropped to the union of their drawn areas, and the widget becomes an IMG_LEVEL over those files."""
        out = []
        for i, w in enumerate(self.widgets):
            if "frame" not in w:
                out.append(w)
                continue
            n = w.get("n", 21)
            frames = [w["frame"](k / (n - 1)) for k in range(n)]
            box = None
            for fr in frames:
                b = fr.getchannel("A").getbbox()
                if b:
                    box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            folder = images / f"level{i}"
            folder.mkdir()
            for k, fr in enumerate(frames):
                fr.crop(box).save(folder / f"{k}.png")
            spec = {key: v for key, v in w.items() if key != "frame"}
            spec.update({"x": box[0], "y": box[1], "dir": f"images/level{i}", "n": n})
            out.append(spec)
        return out

    # -- watch code --

    def _js_specs(self):
        out = []
        for w in self.widgets:
            w = dict(w)
            for key in ("set", "hour_set", "minute_set"):
                if key in w:
                    w[key] = self.glyph_sets[w[key]].name
            if "labels" in w:
                w["labels"] = self.label_sets[w["labels"]].name
            if w["kind"] == "IMG" and "icon" in w:
                w["src"] = f"images/icon/{w.pop('icon')}.png"
            if "color" in w:
                c = w["color"]
                w["color"] = (c[0] << 16) | (c[1] << 8) | c[2]
            if "track" in w:
                c = w["track"]
                w["track"] = (c[0] << 16) | (c[1] << 8) | c[2]
            w.pop("sample", None)
            out.append(w)
        return out

    def _write_code(self):
        p = self.project
        (p / "watchface").mkdir(parents=True, exist_ok=True)
        specs = json.dumps(self._js_specs(), indent=1)
        (p / "watchface" / "index.js").write_text(JS_TEMPLATE.replace("__TITLE__", self.title).replace("__SPECS__", specs))
        (p / "app.js").write_text(APP_JS)
        app = {
            "configVersion": "v2",
            "app": {
                "appId": self.app_id, "appName": self.title, "appType": "watchface",
                "version": {"code": 4, "name": "1.3.0"}, "vender": "apex",
                "description": self.description, "icon": "images/preview.png",
            },
            "permissions": [],
            "runtime": {"apiVersion": {"compatible": "1.0.0", "target": "1.0.1", "minVersion": "1.0.0"}},
            "targets": {
                "gtr-3": {
                    "module": {"watchface": {"path": "watchface/index", "main": 1, "editable": 0, "lockscreen": 1}},
                    "platforms": [{"name": "gtr-3", "deviceSource": 226}, {"name": "gtr-3w", "deviceSource": 227}],
                    "designWidth": 454,
                }
            },
            "i18n": {"en-US": {"appName": self.title}},
            "defaultLanguage": "en-US",
            "debug": False,
        }
        (p / "app.json").write_text(json.dumps(app, indent=2) + "\n")

    # -- preview --

    def preview(self, images: Path, aod=False) -> Image.Image:
        saved = dict(SAMPLE)
        SAMPLE.update(getattr(self, "sample", None) or {})
        try:
            return self._preview(images, aod)
        finally:
            SAMPLE.clear()
            SAMPLE.update(saved)

    def _preview(self, images: Path, aod) -> Image.Image:
        base = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255))
        for w in self.widgets:
            level = w.get("level", "N")
            if aod and "A" not in level or not aod and "N" not in level:
                continue
            draw_widget(base, images, self, w)
        mask = Image.new("L", (SIZE, SIZE), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, SIZE - 1, SIZE - 1), fill=255)
        out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        out.paste(base, (0, 0), mask)
        return out


def _open(images: Path, rel: str) -> Image.Image:
    return Image.open(images / rel.removeprefix("images/"))


def _row(images, parts):
    ims = [_open(images, p) for p in parts]
    return ims, sum(i.width for i in ims)


def draw_widget(base, images, face, w):
    k = w["kind"]
    if k == "IMG":
        src = w.get("src") or f"images/icon/{w['icon']}.png"
        base.alpha_composite(_open(images, src), (int(w["x"]), int(w["y"])))
    elif k == "TIME":
        hs, ms = face.glyph_sets[w["hour_set"]], face.glyph_sets[w["minute_set"]]
        t = SAMPLE["time"]
        for i, ch in enumerate(t[:2]):
            im = _open(images, hs.path(ch))
            base.alpha_composite(im, (int(w["hour_x"] + i * (im.width + w.get("space", 0))), int(w["hour_y"])))
        for i, ch in enumerate(t[2:]):
            im = _open(images, ms.path(ch))
            base.alpha_composite(im, (int(w["minute_x"] + i * (im.width + w.get("space", 0))), int(w["minute_y"])))
    elif k == "ARC":
        frac = 1.0
        if w.get("type"):
            frac = SAMPLE[w["type"]][1] or 1.0
        elif "value" in w:
            frac = w["value"] / 100
        s = 4
        layer = Image.new("RGBA", (SIZE * s, SIZE * s), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cx, cy, r, lw = w["cx"] * s, w["cy"] * s, w["r"] * s, w["width"] * s
        box = (cx - r, cy - r, cx + r, cy + r)

        def arc(a0, a1, color):
            d.arc(box, a0 - 90, a1 - 90, fill=rgba(color), width=lw)
            for a in (a0, a1):  # round caps, as the watch draws them
                rad = math.radians(a - 90)
                mx, my = cx + (r - lw / 2) * math.cos(rad), cy + (r - lw / 2) * math.sin(rad)
                d.ellipse((mx - lw / 2, my - lw / 2, mx + lw / 2, my + lw / 2), fill=rgba(color))

        if "track" in w:
            arc(w["start"], w["end"], w["track"])
        if frac > 0:
            arc(w["start"], w["start"] + (w["end"] - w["start"]) * frac, w["color"])
        base.alpha_composite(layer.resize((SIZE, SIZE), Image.LANCZOS))
    elif k == "HEART_LEVEL":
        bpm = int(SAMPLE["HEART"][0])
        frac = 0 if bpm <= 0 else max(0.0, min(1.0, (bpm - w["min"]) / (w["max"] - w["min"])))
        idx = round(frac * (w["n"] - 1))
        base.alpha_composite(_open(images, f"{w['dir']}/{idx}.png"), (int(w["x"]), int(w["y"])))
    elif k == "WEATHER_ICON":
        base.alpha_composite(_open(images, f"{w['dir']}/{SAMPLE['WEATHER'][0]}.png"), (int(w["x"]), int(w["y"])))
    elif k == "LEVEL":
        frac = SAMPLE[w["type"]][1]
        idx = max(0, min(w["n"] - 1, round(frac * (w["n"] - 1))))
        base.alpha_composite(_open(images, f"{w['dir']}/{idx}.png"), (int(w["x"]), int(w["y"])))
    elif k == "TEXT":
        g = face.glyph_sets[w["set"]]
        value = SAMPLE[w["type"]][0]
        parts = [g.path("dot") if ch == "." else g.path(ch) for ch in value]
        if w.get("unit"):
            parts.append(g.path(w["unit"]))
        ims, total = _row(images, parts)
        x = {"L": w["x"], "C": w["x"] + (w["w"] - total) / 2, "R": w["x"] + w["w"] - total}[w.get("align", "C")]
        for im in ims:
            base.alpha_composite(im, (int(x), int(w["y"])))
            x += im.width
    elif k == "WEEK":
        base.alpha_composite(_open(images, f"images/{face.label_sets[w['labels']].name}/{SAMPLE['week']}.png"), (int(w["x"]), int(w["y"])))
    elif k == "DAY":
        g = face.glyph_sets[w["set"]]
        x = w["x"]
        for ch in SAMPLE["day"]:
            im = _open(images, g.path(ch))
            base.alpha_composite(im, (int(x), int(w["y"])))
            x += im.width


APP_JS = """App({
  globalData: {},
  onCreate() {},
  onDestroy() {},
})
"""

JS_TEMPLATE = """// __TITLE__: a watch face for the Amazfit GTR 3 (454 x 454, Zepp OS 1.0).
// Generated by tools/facekit.py from tools/faces.py; edit those, not this file.

const SPECS = __SPECS__

const digits = (set) => {
  const out = []
  for (let i = 0; i < 10; i++) out.push('images/' + set + '/' + i + '.png')
  return out
}

WatchFace({
  build() {
    const LEVEL = {
      N: hmUI.show_level.ONLY_NORMAL,
      A: hmUI.show_level.ONAL_AOD,
      NA: hmUI.show_level.ONLY_NORMAL | hmUI.show_level.ONAL_AOD,
    }
    const ALIGN = { L: hmUI.align.LEFT, C: hmUI.align.CENTER_H, R: hmUI.align.RIGHT }
    const refresh = []
    SPECS.forEach((w) => {
      const level = LEVEL[w.level || 'N']
      if (w.kind === 'IMG') {
        hmUI.createWidget(hmUI.widget.IMG, { x: w.x, y: w.y, src: w.src, show_level: level })
      } else if (w.kind === 'TIME') {
        hmUI.createWidget(hmUI.widget.IMG_TIME, {
          hour_zero: 1, hour_startX: w.hour_x, hour_startY: w.hour_y, hour_array: digits(w.hour_set), hour_space: w.space || 0,
          minute_zero: 1, minute_startX: w.minute_x, minute_startY: w.minute_y, minute_array: digits(w.minute_set),
          minute_space: w.space || 0,
          show_level: level,
        })
      } else if (w.kind === 'ARC') {
        if (w.track !== undefined) {
          hmUI.createWidget(hmUI.widget.ARC_PROGRESS, {
            x: 0, y: 0, w: 454, h: 454, center_x: w.cx, center_y: w.cy, radius: w.r,
            start_angle: w.start, end_angle: w.end, line_width: w.width, color: w.track, level: 100, show_level: level,
          })
        }
        const arc = {
          x: 0, y: 0, w: 454, h: 454, center_x: w.cx, center_y: w.cy, radius: w.r,
          start_angle: w.start, end_angle: w.end, line_width: w.width, color: w.color, show_level: level,
        }
        if (w.type) arc.type = hmUI.data_type[w.type]
        else arc.level = w.value === undefined ? 100 : w.value
        hmUI.createWidget(hmUI.widget.ARC_PROGRESS, arc)
      } else if (w.kind === 'LEVEL') {
        const frames = []
        for (let i = 0; i < w.n; i++) frames.push(w.dir + '/' + i + '.png')
        hmUI.createWidget(hmUI.widget.IMG_LEVEL, {
          x: w.x, y: w.y, image_array: frames, image_length: w.n, type: hmUI.data_type[w.type], show_level: level,
        })
      } else if (w.kind === 'HEART_LEVEL') {
        // An arc drawn by the watch's live heart rate: frame i of n for min..max bpm, frame 0 with no reading.
        const img = hmUI.createWidget(hmUI.widget.IMG, { x: w.x, y: w.y, src: w.dir + '/0.png', show_level: level })
        const heart = hmSensor.createSensor(hmSensor.id.HEART)
        const update = () => {
          const bpm = heart.last
          let i = 0
          if (bpm > 0) i = Math.round(Math.max(0, Math.min(1, (bpm - w.min) / (w.max - w.min))) * (w.n - 1))
          img.setProperty(hmUI.prop.SRC, w.dir + '/' + i + '.png')
        }
        heart.addEventListener(heart.event.LAST, update)
        refresh.push(update)
        update()
      } else if (w.kind === 'WEATHER_ICON') {
        // The current condition from the watch's weather (synced from the phone), one icon per weather index.
        const frames = []
        for (let i = 0; i < w.n; i++) frames.push(w.dir + '/' + i + '.png')
        hmUI.createWidget(hmUI.widget.IMG_LEVEL, {
          x: w.x, y: w.y, image_array: frames, image_length: w.n, type: hmUI.data_type.WEATHER, show_level: level,
        })
      } else if (w.kind === 'TEXT') {
        const set = w.set
        const text = {
          x: w.x, y: w.y, w: w.w, type: hmUI.data_type[w.type], font_array: digits(set), h_space: 0,
          align_h: ALIGN[w.align || 'C'],
          invalid_image: 'images/' + set + '/none.png',
          dot_image: 'images/' + set + '/dot.png',
          negative_image: 'images/' + set + '/minus.png',
          show_level: level,
        }
        if (w.unit) {
          const unit = 'images/' + set + '/' + w.unit + '.png'
          text.unit_en = unit
          text.unit_sc = unit
          text.unit_tc = unit
        }
        hmUI.createWidget(hmUI.widget.TEXT_IMG, text)
      } else if (w.kind === 'WEEK') {
        const week = []
        for (let i = 1; i <= 7; i++) week.push('images/' + w.labels + '/' + i + '.png')
        hmUI.createWidget(hmUI.widget.IMG_WEEK, { x: w.x, y: w.y, week_en: week, week_tc: week, week_sc: week, show_level: level })
      } else if (w.kind === 'DAY') {
        const d = digits(w.set)
        hmUI.createWidget(hmUI.widget.IMG_DATE, {
          day_startX: w.x, day_startY: w.y, day_align: hmUI.align.LEFT, day_space: 0, day_zero: 1, day_follow: 0,
          day_en_array: d, day_sc_array: d, day_tc_array: d,
          show_level: level,
        })
      }
    })
    if (refresh.length) {
      hmUI.createWidget(hmUI.widget.WIDGET_DELEGATE, { resume_call: () => refresh.forEach((f) => f()) })
    }
  },

  onInit() {},
  onDestroy() {},
})
"""
