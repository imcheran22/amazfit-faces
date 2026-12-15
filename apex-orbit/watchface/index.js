// Apex Orbit: a digital face for the Amazfit GTR 3 (454 x 454, Zepp OS 1.0).
// Layout numbers match tools/make_orbit_assets.py; keep the two in step.

const SIZE = 454
const C = SIZE / 2
const ACCENT = 0x2eccA0
const TRACK = 0x262c34

const TIME_DIGIT_W = 86
const COLON_W = 30
const TIME_Y = 168
const SMALL_W = 22
const DATE_Y = 120
const ICON_Y = 300
const VALUE_Y = 334
const COLUMNS = [112, 227, 342]
const RING_R = 212
const RING_W = 12

const digits = (folder) => {
  const out = []
  for (let i = 0; i < 10; i++) out.push(`images/${folder}/${i}.png`)
  return out
}

WatchFace({
  build() {
    const NORMAL = hmUI.show_level.ONLY_NORMAL
    const AOD = hmUI.show_level.ONAL_AOD
    const timeX = (SIZE - (4 * TIME_DIGIT_W + COLON_W)) / 2

    // Dial and the step ring (gap at six o'clock).
    hmUI.createWidget(hmUI.widget.IMG, { x: 0, y: 0, w: SIZE, h: SIZE, src: 'images/bg/bg.png', show_level: NORMAL })
    // The track is a full ARC_PROGRESS with the same geometry, so it lines up with the progress exactly.
    hmUI.createWidget(hmUI.widget.ARC_PROGRESS, {
      x: 0, y: 0, w: SIZE, h: SIZE,
      center_x: C, center_y: C, radius: RING_R,
      start_angle: -135, end_angle: 135, line_width: RING_W, color: TRACK,
      level: 100,
      show_level: NORMAL,
    })
    hmUI.createWidget(hmUI.widget.ARC_PROGRESS, {
      x: 0, y: 0, w: SIZE, h: SIZE,
      center_x: C, center_y: C, radius: RING_R,
      start_angle: -135, end_angle: 135, line_width: RING_W, color: ACCENT,
      type: hmUI.data_type.STEP,
      show_level: NORMAL,
    })

    // Time: bright when awake, dim on the always-on screen.
    for (const [folder, level] of [['time', NORMAL], ['time_aod', AOD]]) {
      hmUI.createWidget(hmUI.widget.IMG_TIME, {
        hour_zero: 1,
        hour_startX: timeX,
        hour_startY: TIME_Y,
        hour_array: digits(folder),
        hour_space: 0,
        minute_zero: 1,
        minute_startX: timeX + 2 * TIME_DIGIT_W + COLON_W,
        minute_startY: TIME_Y,
        minute_array: digits(folder),
        minute_space: 0,
        show_level: level,
      })
      hmUI.createWidget(hmUI.widget.IMG, {
        x: timeX + 2 * TIME_DIGIT_W, y: TIME_Y, src: `images/${folder}/colon.png`, show_level: level,
      })
    }

    // Weekday and day of month above the time, on both screens.
    const week = []
    for (let i = 1; i <= 7; i++) week.push(`images/week/${i}.png`)
    hmUI.createWidget(hmUI.widget.IMG_WEEK, {
      x: C - 72 - 4, y: DATE_Y,
      week_en: week, week_tc: week, week_sc: week,
      show_level: NORMAL | AOD,
    })
    hmUI.createWidget(hmUI.widget.IMG_DATE, {
      day_startX: C + 4, day_startY: DATE_Y,
      day_align: hmUI.align.LEFT, day_space: 0, day_zero: 1, day_follow: 0,
      day_en_array: digits('num'), day_sc_array: digits('num'), day_tc_array: digits('num'),
      show_level: NORMAL | AOD,
    })

    // Heart rate, steps, battery under the time.
    const columns = [
      { icon: 'heart', type: hmUI.data_type.HEART },
      { icon: 'steps', type: hmUI.data_type.STEP },
      { icon: 'battery', type: hmUI.data_type.BATTERY, unit: 'images/num/percent.png' },
    ]
    columns.forEach((col, i) => {
      const cx = COLUMNS[i]
      hmUI.createWidget(hmUI.widget.IMG, { x: cx - 14, y: ICON_Y, src: `images/icon/${col.icon}.png`, show_level: NORMAL })
      const text = {
        x: cx - 60, y: VALUE_Y, w: 120,
        type: col.type,
        font_array: digits('num'),
        h_space: 0,
        align_h: hmUI.align.CENTER_H,
        invalid_image: 'images/num/none.png',
        dot_image: 'images/num/dot.png',
        show_level: NORMAL,
      }
      if (col.unit) {
        text.unit_en = col.unit
        text.unit_sc = col.unit
        text.unit_tc = col.unit
      }
      hmUI.createWidget(hmUI.widget.TEXT_IMG, text)
    })
  },

  onInit() {},
  onDestroy() {},
})
