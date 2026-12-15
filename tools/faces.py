"""The watch faces. Each one is original artwork; layouts take their mood from the owner's favourites (stacked digits,
colour arcs, small data circles), not their designs. Run: python3 tools/faces.py [slug ...]
"""
import math
import sys

from PIL import ImageDraw

from facekit import C, ICONS, SIZE, WEATHER_CODES, Face, GlyphSet, LabelSet, dim, icon_weather, paint, rgba


def polar(angle, r, cx=C, cy=C):
    a = math.radians(angle - 90)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def small_set(name, font_name, size, color, box, muted):
    w = box[0]
    return GlyphSet(name, font_name, size, color, box, extras={
        "dot": (".", w // 2, muted), "none": ("–", w * 2, muted), "minus": ("-", w, color),
        "pct": ("%", int(w * 1.3), muted), "deg": ("°", int(w * 0.8), color), "km": ("km", int(w * 1.8), muted),
    })


def ring(d, cx, cy, r, color, width=3, fill=None):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=rgba(color), width=width, fill=rgba(fill) if fill else None)


def text_center(cx, y, w, set_, type_, unit=None, level="N"):
    spec = {"kind": "TEXT", "x": int(cx - w / 2), "y": int(y), "w": int(w), "align": "C", "set": set_, "type": type_, "level": level}
    if unit:
        spec["unit"] = unit
    return spec


def icon_at(name, cx, cy, size=24, level="N"):
    return {"kind": "IMG", "icon": name, "x": int(cx - size / 2), "y": int(cy - size / 2), "level": level}


# --- 1. Confetti: cream-over-peach stacked time, four arcs whose icon rides the progress, four open bubbles ---------
# Layout measured from the owner's reference photo (straightened, then mapped onto 454 x 454). Artwork is drawn here.

def confetti():
    HOUR, MINUTE = (255, 234, 186), (255, 186, 172)
    BLUE, CYAN, YELLOW, PINK = (55, 170, 240), (110, 220, 236), (255, 216, 46), (255, 50, 100)
    THIN, OUTLINE, ORANGE, WHITE = (240, 214, 222), (200, 196, 192), (255, 160, 90), (246, 244, 242)
    R, THICK, THINW, GAP = 192, 11, 5, 7.5            # arc centre line, widths, half-gap around the riding icon
    BD, BR = 162, 52                                   # bubble distance from the centre and radius
    bubbles = {0: (C, C - BD), 90: (C + BD, C), 180: (C, C + BD), 270: (C - BD, C)}

    def icon(kind, size, color):
        return ICONS[kind](size, rgba(color))

    def riding_arc(anchor, end, frac, color, ic):
        """Thick colour from [anchor] to the icon, the icon at the progress point, a thin pale line on to [end]."""
        head = anchor + (end - anchor) * frac
        sign = 1 if end > anchor else -1
        segs = []
        if (head - sign * GAP - anchor) * sign > 0:
            segs.append((anchor, head - sign * GAP, R, THICK, color))
        if (end - head - sign * GAP) * sign > 0:
            segs.append((head + sign * GAP, end, R, THINW, THIN))
        return paint(segs, [(ic, head, R)] if ic else [])

    steps_icon, battery_icon = icon("steps", 32, BLUE), icon("battery_badge", 28, CYAN)
    WEATHER_ARC = (200, 250, 0.76)
    weather_head = WEATHER_ARC[0] + (WEATHER_ARC[1] - WEATHER_ARC[0]) * WEATHER_ARC[2]
    sun, heart = icon("sun_spiky", 36, YELLOW), icon("heart_round", 34, PINK)

    def background(im):
        for facing, (bx, by) in bubbles.items():
            im.alpha_composite(paint([(facing + 70, facing + 290, BR, 2.6, OUTLINE)], cx=bx, cy=by))
        # Weather: the band is fixed (watch-face code gets no temperature range to fill against); the condition icon
        # sitting in its gap and the temperature are live.
        im.alpha_composite(riding_arc(*WEATHER_ARC, YELLOW, None))

    # The clock: rounded digits squeezed to the reference's proportions. The minutes carry a black keyline and tuck
    # under the hours by a few pixels, shifted right, so they read as a separate layer floating over the hours.
    box = (76, 106)
    clock = dict(hscale=0.88)
    soft = (3, 0.35)  # a faint halo in each digit's own colour, so the edges melt into the black as on the reference
    sets = {
        "hour": GlyphSet("hour", "rounded-xb", 124, HOUR, box, glow=soft, **clock),
        "minute": GlyphSet("minute", "rounded-xb", 124, MINUTE, box, keyline=3, glow=soft, **clock),
        "hour_aod": GlyphSet("hour_aod", "rounded-xb", 124, dim(HOUR, 0.6), box, **clock),
        "minute_aod": GlyphSet("minute_aod", "rounded-xb", 124, dim(MINUTE, 0.6), box, keyline=3, **clock),
        "num": small_set("num", "rounded-md", 34, WHITE, (19, 32), (170, 168, 166)),
    }
    sets["num"].hscale = 0.9
    sets["num"].extras["h"] = ("h", 19, WHITE)
    sets["num"].extras["pct"] = ("%", 26, WHITE)
    labels = {"week": LabelSet("week", "rounded-xb", 26, ORANGE, (66, 30))}
    icons = {"run": ("run", 36, rgba(BLUE)), "sleep": ("sleep", 32, rgba(BLUE)), "stand": ("stand", 34, rgba(BLUE))}
    hx, hy, mx, my = C - box[0], 116, C - box[0] + 6, 200   # minutes overlap the hours by ~8 px, 6 px to the right
    widgets = [
        {"kind": "IMG", "src": "images/bg/bg.png", "x": 0, "y": 0, "level": "N"},
        {"kind": "LEVEL", "type": "STEP", "n": 21, "level": "N",
         "frame": lambda f: riding_arc(-68, -24, f, BLUE, steps_icon)},
        {"kind": "LEVEL", "type": "BATTERY", "n": 21, "level": "N",
         "frame": lambda f: riding_arc(68, 24, f, CYAN, battery_icon)},
        {"kind": "HEART_LEVEL", "min": 40, "max": 180, "n": 21, "level": "N",
         "frame": lambda f: riding_arc(148, 110, f, PINK, heart)},
        {"kind": "WEATHER_ICON", "n": WEATHER_CODES, "level": "N",
         "frame": lambda f: paint([], [(icon_weather(round(f * (WEATHER_CODES - 1)), 34), weather_head, R)])},
        text_center(118, 103, 90, "num", "STEP"),
        text_center(336, 103, 90, "num", "BATTERY", "pct"),
        text_center(124, 318, 80, "num", "WEATHER_CURRENT", "deg"),
        text_center(330, 318, 80, "num", "HEART"),
        icon_at("run", C, C - BD - 20, 36), text_center(C, C - BD + 5, 90, "num", "FAT_BURN"),
        icon_at("sleep", C + BD, C - 20, 32), text_center(C + BD, C + 5, 90, "num", "SLEEP", "h"),
        icon_at("stand", C, C + BD - 20, 34), text_center(C, C + BD + 5, 90, "num", "STAND"),
        {"kind": "WEEK", "labels": "week", "x": C - BD - 33, "y": C - 36, "level": "NA"},
        {"kind": "DAY", "set": "num", "x": C - BD - 20, "y": C + 5, "level": "NA"},
        {"kind": "TIME", "hour_set": "hour", "minute_set": "minute", "hour_x": hx, "hour_y": hy,
         "minute_x": mx, "minute_y": my, "level": "N"},
        {"kind": "TIME", "hour_set": "hour_aod", "minute_set": "minute_aod", "hour_x": hx, "hour_y": hy,
         "minute_x": mx, "minute_y": my, "level": "A"},
    ]
    face = Face("confetti", "Confetti", "Cream and peach stacked time, steps, battery, weather and heart arcs, "
                "active minutes, sleep, stand hours and date", 1078422, background, sets, labels, icons, widgets)
    face.sample = {"time": "1819", "week": 4, "day": "18", "STEP": ("5519", 0.59), "BATTERY": ("66", 0.66),
                   "HEART": ("70", None), "WEATHER_CURRENT": ("23", None), "FAT_BURN": ("137", None),
                   "SLEEP": ("0", None), "STAND": ("2", None)}
    return face


# --- Bubble face: the older stacked-time layout, kept for Fruit Pop ---------------------------------------------------

def bubble_face(slug, title, app_id, *, hour=(246, 226, 196), minute=(247, 166, 184),
             arcs=None, bubbles=None, week_color=(250, 160, 80), icons_extra=None, description=None):
    arcs = arcs or [
        # (centre angle, data type or None, colour, icon, icon colour)
        (315, "STEP", (75, 163, 242), "steps"),
        (45, "BATTERY", (93, 213, 230), "battery"),
        (135, None, (245, 92, 110), "heart"),
        (225, None, (250, 206, 70), "sun"),
    ]
    arc_values = {315: ("STEP", None), 45: ("BATTERY", "pct"), 135: ("HEART", None), 225: ("WEATHER_CURRENT", "deg")}
    bubbles = bubbles or {0: ("flame", "CAL"), 90: ("drop", "SPO2"), 180: ("bolt", "PAI_WEEKLY")}
    bubble_r, bubble_at = 40, 165

    def background(im):
        d = ImageDraw.Draw(im)
        for a in (0, 90, 180, 270):
            x, y = polar(a, bubble_at)
            ring(d, x, y, bubble_r, (74, 78, 88), width=3)

    digit_box = (82, 112)
    sets = {
        "hour": GlyphSet("hour", "fredoka-bold", 142, hour, digit_box),
        "minute": GlyphSet("minute", "fredoka-bold", 142, minute, digit_box),
        "hour_aod": GlyphSet("hour_aod", "fredoka-bold", 142, dim(hour, 0.55), digit_box),
        "minute_aod": GlyphSet("minute_aod", "fredoka-bold", 142, dim(minute, 0.55), digit_box),
        "num": small_set("num", "fredoka-semibold", 28, (240, 240, 244), (17, 30), (150, 155, 165)),
    }
    labels = {"week": LabelSet("week", "fredoka-bold", 22, week_color, (60, 26))}
    icons = {}
    widgets = [{"kind": "IMG", "src": "images/bg/bg.png", "x": 0, "y": 0, "level": "N"}]
    for angle, type_, color, icon in arcs:
        widgets.append({"kind": "ARC", "cx": C, "cy": C, "r": 210, "width": 10, "start": angle - 24, "end": angle + 24,
                        "color": color, "track": (40, 43, 50), **({"type": type_} if type_ else {"value": 100}), "level": "N"})
        icons[icon] = (icon, 24, rgba(color))
        ix, iy = polar(angle - 33, 199)
        widgets.append(icon_at(icon, ix, iy, 24))
        vt, unit = arc_values[angle]
        vx, vy = polar(angle, 166)
        widgets.append(text_center(vx, vy - 15, 84, "num", vt, unit))
    bubble_colors = {"flame": (250, 140, 70), "drop": (90, 170, 250), "bolt": (120, 220, 120)}
    for angle, (icon, data) in bubbles.items():
        bx, by = polar(angle, bubble_at)
        if data:
            icons[icon] = (icon, 24, rgba(bubble_colors.get(icon, (236, 236, 240))))
            widgets.append(icon_at(icon, bx, by - 15, 24))
            widgets.append(text_center(bx, by - 1, 76, "num", data))
        else:
            icons[icon] = (icon, 50, None)
            widgets.append(icon_at(icon, bx, by, 50))
    if icons_extra:
        icons.update(icons_extra)
    lx, ly = polar(270, bubble_at)
    widgets += [
        {"kind": "WEEK", "labels": "week", "x": int(lx - 30), "y": int(ly - 28), "level": "NA"},
        {"kind": "DAY", "set": "num", "x": int(lx - 17), "y": int(ly + 1), "level": "NA"},
        {"kind": "TIME", "hour_set": "hour", "minute_set": "minute", "hour_x": C - 82, "hour_y": 112,
         "minute_x": C - 82, "minute_y": 226, "level": "N"},
        {"kind": "TIME", "hour_set": "hour_aod", "minute_set": "minute_aod", "hour_x": C - 82, "hour_y": 112,
         "minute_x": C - 82, "minute_y": 226, "level": "A"},
    ]
    return Face(slug, title, description or "Stacked time, colour arcs and data bubbles", app_id, background, sets, labels, icons, widgets)


# --- 2. Fruit Pop: lavender time, bright arcs, fruit and flower bubbles ---------------------------------------------

def fruit_pop():
    return bubble_face(
        "fruit-pop", "Fruit Pop", 1078423,
        hour=(222, 204, 250), minute=(222, 204, 250),
        arcs=[(315, "STEP", (240, 90, 200), "steps"), (45, "BATTERY", (90, 220, 110), "battery"),
              (135, None, (240, 70, 90), "heart"), (225, None, (250, 150, 60), "sun")],
        bubbles={0: ("icecream", None), 90: ("watermelon", None), 180: ("daisy", None)},
        week_color=(80, 140, 255),
        description="Lavender time, bright arcs, fruit and flower bubbles",
    )


# --- 3. Magenta Sport: tall condensed time, step scale, side columns ------------------------------------------------

def magenta_sport():
    MAG = (240, 53, 154)
    GREY = (205, 210, 220)

    def background(im):
        d = ImageDraw.Draw(im)
        for i in range(70, 0, -1):  # deep navy glow toward the centre
            r = SIZE / 2 * i / 70
            t = 1 - i / 70
            d.ellipse((C - r, C - r, C + r, C + r), fill=(int(4 + 10 * t), int(6 + 12 * t), int(14 + 26 * t), 255))
        for k in range(41):  # the step scale's ticks
            a = -60 + k * 3
            long = k % 5 == 0
            x0, y0 = polar(a, 214)
            x1, y1 = polar(a, 204 if long else 209)
            d.line((x0, y0, x1, y1), fill=(150, 156, 170, 255) if long else (80, 86, 100, 255), width=3 if long else 2)
        ring(d, C, 386, 34, (40, 44, 60), width=2)

    box = (78, 124)
    sets = {
        "hour": GlyphSet("hour", "barlow-semibold", 168, GREY, box),
        "minute": GlyphSet("minute", "barlow-semibold", 168, MAG, box),
        "hour_aod": GlyphSet("hour_aod", "barlow-semibold", 168, dim(GREY, 0.5), box),
        "minute_aod": GlyphSet("minute_aod", "barlow-semibold", 168, dim(MAG, 0.6), box),
        "num": small_set("num", "barlow-semibold", 34, (236, 238, 244), (17, 34), (140, 146, 160)),
    }
    labels = {"week": LabelSet("week", "barlow-semibold", 28, (170, 176, 190), (52, 30))}
    icons = {"heart": ("heart", 24, rgba((245, 80, 110))), "drop": ("drop", 22, rgba((90, 170, 250))),
             "sun": ("sun", 26, rgba((250, 200, 70))), "flame": ("flame", 24, rgba((250, 130, 60)))}
    widgets = [
        {"kind": "IMG", "src": "images/bg/bg.png", "x": 0, "y": 0, "level": "N"},
        {"kind": "ARC", "cx": C, "cy": C, "r": 198, "width": 6, "start": -60, "end": 60, "color": MAG, "track": (36, 40, 56),
         "type": "STEP", "level": "N"},
        {"kind": "WEEK", "labels": "week", "x": C - 52, "y": 54, "level": "NA"},
        {"kind": "DAY", "set": "num", "x": C + 4, "y": 52, "level": "NA"},
        {"kind": "TIME", "hour_set": "hour", "minute_set": "minute", "hour_x": C - 78, "hour_y": 92,
         "minute_x": C - 78, "minute_y": 216, "level": "N"},
        {"kind": "TIME", "hour_set": "hour_aod", "minute_set": "minute_aod", "hour_x": C - 78, "hour_y": 92,
         "minute_x": C - 78, "minute_y": 216, "level": "A"},
        icon_at("heart", 82, 160), text_center(82, 178, 90, "num", "HEART"),
        icon_at("drop", 82, 262), text_center(82, 280, 90, "num", "SPO2", "pct"),
        icon_at("sun", 372, 160), text_center(372, 178, 90, "num", "WEATHER_CURRENT", "deg"),
        icon_at("flame", 372, 262), text_center(372, 280, 90, "num", "CAL"),
        {"kind": "ARC", "cx": C, "cy": 386, "r": 30, "width": 5, "start": 0, "end": 360, "color": MAG, "type": "BATTERY", "level": "N"},
        text_center(C, 369, 70, "num", "BATTERY"),
    ]
    return Face("magenta-sport", "Magenta Sport", "Tall time, step scale, heart, SpO2, weather, calories, battery",
                1078424, background, sets, labels, icons, widgets)


# --- 4. Petal Rings: three rings on the left, time and stats on the right -------------------------------------------

def petal_rings():
    PINK = (236, 92, 178)

    def background(im):
        pass

    sets = {
        "time": GlyphSet("time", "inter-bold", 76, (248, 246, 250), (50, 70), extras={"colon": (":", 18, PINK)}),
        "time_aod": GlyphSet("time_aod", "inter-bold", 76, (130, 126, 136), (50, 70), extras={"colon": (":", 18, (110, 70, 100))}),
        "num": small_set("num", "inter-semibold", 24, (240, 236, 244), (16, 28), (160, 150, 170)),
    }
    labels = {"week": LabelSet("week", "inter-semibold", 22, PINK, (56, 28))}
    icons = {"heart": ("heart", 20, rgba(PINK)), "steps": ("steps", 20, rgba(PINK)), "flame": ("flame", 20, rgba(PINK)),
             "route": ("route", 18, rgba((200, 190, 210)))}
    rings = [(205, "STEP", (226, 80, 170), (58, 26, 50)), (181, "CAL", (190, 120, 196), (48, 30, 52)),
             (157, "BATTERY", (226, 214, 232), (44, 40, 48))]
    widgets = []
    for r, t, color, track in rings:
        widgets.append({"kind": "ARC", "cx": C, "cy": C, "r": r, "width": 16, "start": 200, "end": 340, "color": color,
                        "track": track, "type": t, "level": "N"})
    tx = 196
    widgets += [
        text_center(296, 96, 90, "num", "BATTERY", "pct"),
        {"kind": "WEEK", "labels": "week", "x": 238, "y": 128, "level": "NA"},
        {"kind": "DAY", "set": "num", "x": 298, "y": 128, "level": "NA"},
        {"kind": "TIME", "hour_set": "time", "minute_set": "time", "hour_x": tx, "hour_y": 160,
         "minute_x": tx + 2 * 50 + 18, "minute_y": 160, "level": "N"},
        {"kind": "IMG", "src": "images/time/colon.png", "x": tx + 100, "y": 160, "level": "N"},
        {"kind": "TIME", "hour_set": "time_aod", "minute_set": "time_aod", "hour_x": tx, "hour_y": 160,
         "minute_x": tx + 2 * 50 + 18, "minute_y": 160, "level": "A"},
        {"kind": "IMG", "src": "images/time_aod/colon.png", "x": tx + 100, "y": 160, "level": "A"},
        icon_at("route", 222, 255), {"kind": "TEXT", "x": 238, "y": 241, "w": 120, "align": "L", "set": "num", "type": "DISTANCE", "unit": "km", "level": "N"},
        icon_at("heart", 222, 294), {"kind": "TEXT", "x": 238, "y": 280, "w": 120, "align": "L", "set": "num", "type": "HEART", "level": "N"},
        icon_at("steps", 222, 330), {"kind": "TEXT", "x": 238, "y": 316, "w": 120, "align": "L", "set": "num", "type": "STEP", "level": "N"},
        icon_at("flame", 222, 366), {"kind": "TEXT", "x": 238, "y": 352, "w": 120, "align": "L", "set": "num", "type": "CAL", "level": "N"},
    ]
    return Face("petal-rings", "Petal Rings", "Steps, calories and battery rings with time and stats",
                1078425, background, sets, labels, icons, widgets)


# --- 5. Duo Circles: outlined hour over solid minute, three data circles --------------------------------------------

def duo_circles():
    PURPLE = (168, 92, 255)
    circles = [((126, 140), 40, "STEP", "steps", PURPLE), ((92, 238), 36, None, "heart", (240, 76, 96)),
               ((136, 336), 44, "BATTERY", "bolt", (250, 250, 252))]

    def background(im):
        d = ImageDraw.Draw(im)
        (cx, cy), r = circles[2][0], circles[2][1]
        d.ellipse((cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4), fill=rgba((96, 44, 170)))
        for i, a in enumerate((-10, 0, 10)):  # three small dots near twelve o'clock
            x, y = polar(a, 214)
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=rgba(PURPLE if i == 1 else (70, 60, 90)))

    box = (80, 104)
    sets = {
        "hour": GlyphSet("hour", "inter-bold", 112, (246, 246, 250), box, outline=3),
        "minute": GlyphSet("minute", "inter-bold", 112, (246, 246, 250), box),
        "hour_aod": GlyphSet("hour_aod", "inter-bold", 112, (120, 120, 128), box, outline=2),
        "minute_aod": GlyphSet("minute_aod", "inter-bold", 112, (120, 120, 128), box),
        "num": small_set("num", "inter-semibold", 20, (240, 240, 246), (14, 24), (150, 150, 165)),
        "date": small_set("date", "inter-semibold", 30, (236, 236, 242), (20, 34), (150, 150, 165)),
    }
    labels = {"week": LabelSet("week", "inter-semibold", 28, PURPLE, (70, 34))}
    icons = {}
    widgets = [{"kind": "IMG", "src": "images/bg/bg.png", "x": 0, "y": 0, "level": "N"}]
    for (cx, cy), r, t, icon, color in circles:
        spec = {"kind": "ARC", "cx": cx, "cy": cy, "r": r, "width": 6, "start": 0, "end": 360, "color": color,
                "track": (44, 40, 58), "level": "N"}
        spec.update({"type": t} if t else {"value": 100})
        widgets.append(spec)
        icons[icon] = (icon, 20, rgba(color if icon != "bolt" else (250, 250, 252)))
        widgets.append(icon_at(icon, cx, cy - 11, 20))
        widgets.append(text_center(cx, cy + 1, 2 * r - 12, "num", t or "HEART"))
    hx = 236
    widgets += [
        {"kind": "TIME", "hour_set": "hour", "minute_set": "minute", "hour_x": hx, "hour_y": 100, "minute_x": hx, "minute_y": 206, "level": "N"},
        {"kind": "TIME", "hour_set": "hour_aod", "minute_set": "minute_aod", "hour_x": hx, "hour_y": 100, "minute_x": hx, "minute_y": 206, "level": "A"},
        {"kind": "WEEK", "labels": "week", "x": hx + 4, "y": 318, "level": "NA"},
        {"kind": "DAY", "set": "date", "x": hx + 78, "y": 318, "level": "NA"},
    ]
    return Face("duo-circles", "Duo Circles", "Outlined hour, solid minute, steps, heart and battery circles",
                1078426, background, sets, labels, icons, widgets)


FACES = {f.slug: f for f in (confetti(), fruit_pop(), magenta_sport(), petal_rings(), duo_circles())}

if __name__ == "__main__":
    for slug in sys.argv[1:] or FACES:
        FACES[slug].build()
        print("built", slug)
