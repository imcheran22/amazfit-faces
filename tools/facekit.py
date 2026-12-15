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
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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
}
WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

# Readings used only for the previews.
SAMPLE = {
    "time": "1008", "week": 1, "day": "15",
    "STEP": ("7620", 0.76), "CAL": ("412", 0.69), "BATTERY": ("53", 0.53), "HEART": ("72", None),
    "SPO2": ("97", None), "PAI_WEEKLY": ("64", 0.64), "WEATHER_CURRENT": ("23", None), "DISTANCE": ("5.4", None),
}


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)


def dim(c, f=0.5):
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f), 255)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONTS[name], size)


# --- glyph sets -----------------------------------------------------------------------------------------------------

def glyph(text, f, box, color, *, baseline=0.86, outline: int = 0) -> Image.Image:
    """Text centred in a fixed box on a shared baseline. With [outline], only the outline is drawn."""
    w, h = box
    s = 2
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    big = f.font_variant(size=f.size * s)
    tw = d.textlength(text, font=big)
    pos = ((w * s - tw) / 2, h * s * baseline)
    if outline:
        d.text(pos, text, font=big, fill=(0, 0, 0, 0), anchor="ls", stroke_width=outline * s, stroke_fill=rgba(color))
        # cut the inside back out, so only the ring of the stroke stays
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).text(pos, text, font=big, fill=255, anchor="ls")
        im.putalpha(Image.composite(Image.new("L", im.size, 0), im.getchannel("A"), mask))
    else:
        d.text(pos, text, font=big, fill=rgba(color), anchor="ls")
    return im.resize((w, h), Image.LANCZOS)


class GlyphSet:
    """Digits 0-9 plus extra symbols, each a fixed-size image, in images/<name>/."""

    def __init__(self, name, font_name, size, color, box, *, outline=0, extras=None, baseline=0.86):
        self.name, self.font_name, self.size, self.color, self.box = name, font_name, size, color, box
        self.outline, self.baseline = outline, baseline
        self.extras = extras or {}

    def write(self, images: Path):
        folder = images / self.name
        folder.mkdir(parents=True, exist_ok=True)
        f = font(self.font_name, self.size)
        for i in range(10):
            glyph(str(i), f, self.box, self.color, baseline=self.baseline, outline=self.outline).save(folder / f"{i}.png")
        for key, (text, width, color) in self.extras.items():
            glyph(text, f, (width, self.box[1]), color or self.color, baseline=self.baseline, outline=self.outline).save(folder / f"{key}.png")

    def path(self, ch: str) -> str:
        return f"images/{self.name}/{ch}.png"


class LabelSet:
    """Seven weekday labels in images/<name>/1..7.png."""

    def __init__(self, name, font_name, size, color, box):
        self.name, self.font_name, self.size, self.color, self.box = name, font_name, size, color, box

    def write(self, images: Path):
        folder = images / self.name
        folder.mkdir(parents=True, exist_ok=True)
        f = font(self.font_name, self.size)
        for i, day in enumerate(WEEKDAYS, start=1):
            glyph(day, f, self.box, self.color).save(folder / f"{i}.png")


# --- icons (drawn at 4x, then reduced) ------------------------------------------------------------------------------

def _canvas(size):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), s


def _done(im, size):
    return im.resize((size, size), Image.LANCZOS)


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
    return _done(im, size)


def icon_watermelon(size, _color=None):
    im, d, s = _canvas(size)
    box = (s * 0.04, s * -0.3, s * 0.96, s * 0.84)
    d.pieslice(box, 20, 160, fill=(60, 170, 80, 255))
    inner = (s * 0.11, s * -0.23, s * 0.89, s * 0.77)
    d.pieslice(inner, 20, 160, fill=(245, 90, 100, 255))
    for x, y in ((0.36, 0.5), (0.5, 0.58), (0.64, 0.5), (0.43, 0.38), (0.57, 0.38)):
        d.ellipse((s * (x - 0.03), s * (y - 0.045), s * (x + 0.03), s * (y + 0.045)), fill=(30, 30, 30, 255))
    return _done(im, size)


def icon_daisy(size, _color=None):
    im, d, s = _canvas(size)
    for k in range(10):
        a = math.radians(k * 36)
        cx, cy = s / 2 + s * 0.28 * math.cos(a), s / 2 + s * 0.28 * math.sin(a)
        d.ellipse((cx - s * 0.13, cy - s * 0.13, cx + s * 0.13, cy + s * 0.13), fill=(250, 250, 245, 255))
    d.ellipse((s * 0.33, s * 0.33, s * 0.67, s * 0.67), fill=(250, 200, 50, 255))
    return _done(im, size)


ICONS = {
    "heart": icon_heart, "steps": icon_steps, "battery": icon_battery, "bolt": icon_bolt, "flame": icon_flame,
    "drop": icon_drop, "sun": icon_sun, "route": icon_route, "icecream": icon_ice_cream,
    "watermelon": icon_watermelon, "daisy": icon_daisy,
}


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
        images.mkdir(parents=True, exist_ok=True)
        bg = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255))
        self.background(bg)
        (images / "bg").mkdir(exist_ok=True)
        bg.save(images / "bg" / "bg.png")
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
                "version": {"code": 1, "name": "1.0.0"}, "vender": "apex",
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
  },

  onInit() {},
  onDestroy() {},
})
"""
