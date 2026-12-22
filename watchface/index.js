// Makima watchface for Zepp OS devices with API_LEVEL >= 4.2. Assets: tools/gen_assets.py
import { createWidget, widget, align, data_type, prop, show_level } from '@zos/ui'
import { Sleep } from '@zos/sensor'
import { launchApp } from '@zos/router'
import { getDeviceInfo } from '@zos/device'

const range = (n, f) => Array.from({ length: n }, (_, i) => f(i))
const digits = (p) => range(10, (i) => `${p}_${i}.png`)

// The design is 466x466 and scaled by k. Rectangular screens keep it centered (oy = black bar).
// s() must stay identical to sc() in tools/gen_assets.py.
let W = 466
let H = 466
try { ({ width: W, height: H } = getDeviceInfo()) } catch (e) { console.log('[makima] getDeviceInfo failed: ' + e) }
const k = W / 466
const oy = Math.floor((H - W) / 2)
const s = (v) => Math.max(1, Math.round(v * k))
const X = (v) => Math.round(v * k)
const Y = (v) => Math.round(v * k) + oy

// DEBUG: print any widget error on the watch screen itself (set false before release)
const DEBUG = true
let errY = Y(60)

// Every widget gets an explicit show_level because the docs do not state the default.
const NORMAL = show_level ? { show_level: show_level.ONLY_NORMAL } : {}
const AOD = show_level ? { show_level: show_level.ONLY_AOD } : null
const mk = (type, opt) => createWidget(type, { ...NORMAL, ...opt })

const safe = (name, fn) => {
  try { fn() } catch (e) {
    console.log('[makima] ' + name + ' failed: ' + e)
    if (DEBUG) {
      try {
        mk(widget.TEXT, { x: X(70), y: errY, w: s(330), h: s(40), text_size: s(14), color: 0xffff00, text: name + ': ' + e })
        errY += s(42)
      } catch (e2) { /* nothing more we can do */ }
    }
  }
}

// numeric stats (centered image-font); x, y, w are design (466) coordinates
const stat = (type, x, y, w, extra = {}) =>
  mk(widget.TEXT_IMG, {
    x: X(x), y: Y(y), w: s(w), h: s(20), type, font_array: digits('stat'), h_space: 0,
    align_h: align.CENTER_H, padding: false, ...extra,
  })

// shortcut: tap target is unverified, check on a real watch and adjust
const WORKOUT_APP = { url: 'activityListScreen', native: true }

WatchFace({
  build() {
    if (DEBUG) mk(widget.FILL_RECT, { x: 0, y: 0, w: W, h: H, color: 0x300000 }) // dark red = build() is running
    safe('bg', () => mk(widget.IMG, { x: 0, y: 0, w: W, h: H, src: 'bg.png' }))

    safe('time', () => {
      // time 10:09 + seconds + AM/PM
      const hx = X(120)
      const colonX = hx + 2 * s(40)
      mk(widget.IMG, { x: colonX, y: Y(307), src: 'colon.png' })
      mk(widget.IMG_TIME, {
        hour_zero: 1,
        hour_startX: hx, hour_startY: Y(307), hour_array: digits('time'), hour_space: 0, hour_align: align.LEFT,
        minute_zero: 1,
        minute_startX: colonX + s(22), minute_startY: Y(307), minute_array: digits('time'), minute_space: 0, minute_align: align.LEFT,
        second_zero: 1,
        second_startX: X(320), second_startY: Y(320), second_array: digits('sec'), second_space: 0, second_align: align.LEFT,
        am_x: X(319), am_y: Y(348), am_en_path: 'am.png', am_sc_path: 'am.png', am_tc_path: 'am.png',
        pm_x: X(319), pm_y: Y(348), pm_en_path: 'pm.png', pm_sc_path: 'pm.png', pm_tc_path: 'pm.png',
      })
    })

    safe('date', () => {
      // weekday + date
      const wk = range(7, (i) => `week_${i}.png`)
      const mo = range(12, (i) => `month_${i}.png`)
      mk(widget.IMG_WEEK, { x: X(183), y: Y(273), week_en: wk, week_tc: wk, week_sc: wk })
      mk(widget.IMG_DATE, {
        day_startX: X(182), day_startY: Y(290), day_zero: 1, day_space: s(2), day_en_array: digits('date'), day_sc_array: digits('date'), day_tc_array: digits('date'),
        month_startX: X(205), month_startY: Y(290), month_is_character: true, month_en_array: mo, month_sc_array: mo, month_tc_array: mo,
        year_startX: X(246), year_startY: Y(290), year_zero: 1, year_space: 0, year_en_array: digits('date'), year_sc_array: digits('date'), year_tc_array: digits('date'),
      })
    })

    safe('stats', () => {
      stat(data_type.HEART, 29, 135, 70)
      stat(data_type.STEP, 13, 212, 70)
      stat(data_type.BIO_CHARGE, 22, 288, 70) // needs API_LEVEL 4.2+
      stat(data_type.CAL, 367, 139, 70)
      stat(data_type.BATTERY, 186, 384, 50, { align_h: align.LEFT, unit_en: 'stat_pct.png', unit_sc: 'stat_pct.png', unit_tc: 'stat_pct.png' })
    })

    safe('weather', () => {
      // weather: icon + temperature
      mk(widget.IMG_LEVEL, { x: X(252), y: Y(386), image_array: range(29, (i) => `w_${i}.png`), image_length: 29, type: data_type.WEATHER_CURRENT })
      stat(data_type.WEATHER_CURRENT, 285, 384, 50, {
        align_h: align.LEFT, negative_image: 'stat_minus.png',
        unit_en: 'stat_deg.png', unit_sc: 'stat_deg.png', unit_tc: 'stat_deg.png',
      })
    })

    safe('sleep', () => {
      // sleep "7h 30m": no TEXT_IMG data type for it, so read the sensor
      const sleep = new Sleep()
      const sleepTxt = mk(widget.TEXT, {
        x: X(362), y: Y(289), w: s(90), h: s(20), text_size: s(13), color: 0xf0f0f0, align_h: align.CENTER_H, align_v: align.CENTER_V, text: '--',
      })
      const showSleep = () => {
        sleep.updateInfo()
        const t = sleep.getInfo().totalTime || 0 // minutes
        sleepTxt.setProperty(prop.TEXT, `${Math.floor(t / 60)}h ${t % 60}m`)
      }
      showSleep()
      // shortcut: sleep refreshes only on watchface load, add sleep.onChange(showSleep) if the API has it
    })

    safe('pai', () => stat(data_type.PAI_DAILY, 385, 218, 66))

    safe('workout', () => {
      // tap area over the PAI panel
      mk(widget.BUTTON, {
        x: X(385), y: Y(186), w: s(66), h: s(66), normal_src: 'btn.png', press_src: 'btn.png',
        click_func: () => launchApp(WORKOUT_APP),
      })
    })

    // Always-On Display: black background, pure white, no seconds, few lit pixels (docs: < 10%)
    safe('aod', () => {
      if (!AOD) return
      const aod = (type, opt) => createWidget(type, { ...AOD, ...opt })
      const cw = s(32)
      const colonW = s(14)
      const tx = Math.round((W - (4 * cw + colonW)) / 2)
      aod(widget.IMG, { x: tx + 2 * cw, y: Y(208), src: 'aod_colon.png' })
      aod(widget.IMG_TIME, {
        hour_zero: 1, hour_startX: tx, hour_startY: Y(208), hour_array: digits('aod_time'), hour_space: 0, hour_align: align.LEFT,
        minute_zero: 1, minute_startX: tx + 2 * cw + colonW, minute_startY: Y(208), minute_array: digits('aod_time'), minute_space: 0, minute_align: align.LEFT,
      })
      const wk = range(7, (i) => `aod_week_${i}.png`)
      const mo = range(12, (i) => `aod_month_${i}.png`)
      aod(widget.IMG_WEEK, { x: Math.round((W - s(100)) / 2), y: Y(160), week_en: wk, week_tc: wk, week_sc: wk })
      const dw = 2 * s(10) + s(6) + s(32)
      const dx = Math.round((W - dw) / 2)
      aod(widget.IMG_DATE, {
        day_startX: dx, day_startY: Y(182), day_zero: 1, day_space: 0, day_en_array: digits('aod_s'), day_sc_array: digits('aod_s'), day_tc_array: digits('aod_s'),
        month_startX: dx + 2 * s(10) + s(6), month_startY: Y(182), month_is_character: true, month_en_array: mo, month_sc_array: mo, month_tc_array: mo,
      })
      const row = (type, y, extra = {}) => aod(widget.TEXT_IMG, {
        x: Math.round((W - s(120)) / 2), y: Y(y), w: s(120), h: s(18), type, font_array: digits('aod_s'), h_space: 0,
        align_h: align.CENTER_H, padding: false, ...extra,
      })
      row(data_type.STEP, 284)
      row(data_type.BATTERY, 308, { unit_en: 'aod_s_pct.png', unit_sc: 'aod_s_pct.png', unit_tc: 'aod_s_pct.png' })
    })
  },
})
