"""Generate every watchface asset for all supported devices (API_LEVEL >= 4.2).
Run: python tools/gen_assets.py   (needs Pillow + numpy)

* Background art comes from referensi-design/image-1.png; the live values in it are erased and
  re-drawn by watchface/index.js.
* Everything is scaled from the 466x466 design by K = width/466. Rectangular screens keep the
  round design centered (black bars top/bottom).
* aod_* files are the Always-On Display set: pure white on black, no seconds.
index.js rounds sizes with the same formula, keep sc() and s() in sync.
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, 'referensi-design', 'image-1.png')
ZEPP_DIGITS = os.path.join(ROOT, 'tools', 'fonts', 'Zepp-OS-Number-Condensed-Bold.ttf')
RED = (214, 48, 48, 255)
SOFT_RED = (200, 70, 70, 255)
WHITE = (240, 240, 240, 255)
PURE = (255, 255, 255, 255)

# devices to build assets for (BioCharge needs API_LEVEL >= 4.2)
TARGETS = ['466x466-amazfit-active-3-premium']  # add more folders here to support other devices


def font(size, var='Bold Condensed'):
    f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', size)
    f.set_variation_by_name(var)
    return f


def fit_zepp(target_h):
    """Zepp OS Number Condensed Bold sized so a digit is target_h px tall"""
    size = 6
    while True:
        f = ImageFont.truetype(ZEPP_DIGITS, size)
        b = f.getbbox('0')
        if b[3] - b[1] >= target_h:
            return f
        size += 1


def distress(im, amount=0.012):
    """punch random speckles out of the alpha channel for the grungy look"""
    a = np.array(im)
    r = np.random.RandomState(3).rand(*a.shape[:2])
    holes = (r < amount).astype('uint8') * 255
    holes = np.array(Image.fromarray(holes).filter(ImageFilter.MaxFilter(3))) > 0
    a[..., 3] = np.where(holes, a[..., 3] * 0.1, a[..., 3]).astype('uint8')
    return Image.fromarray(a)


def glyph(ch, f, w, h, color, dist=False, baseline=False):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    b = d.textbbox((0, 0), ch, font=f)
    x = (w - (b[2] - b[0])) // 2 - b[0]
    y = (h - (b[3] - b[1])) // 2 - b[1]
    if baseline:  # same baseline as digits, so '.' sits low and '°' sits high
        zb = d.textbbox((0, 0), '0', font=f)
        y = (h - (zb[3] - zb[1])) // 2 - zb[1]
    d.text((x, y), ch, font=f, fill=color)
    return distress(im) if dist else im


def text_img(txt, f, color, spacing, h, w=None):
    """letter-spaced text centered on a fixed-size transparent canvas"""
    widths = [f.getlength(c) for c in txt]
    tw = int(sum(widths) + spacing * (len(txt) - 1))
    w = w or tw + 4  # pad: int() rounding would clip the last glyph
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = (w - tw) / 2
    asc = f.getbbox('H')
    y = (h - (asc[3] - asc[1])) // 2 - asc[1]
    for c, cw in zip(txt, widths):
        d.text((x, y), c, font=f, fill=color)
        x += cw + spacing
    return im


# ---------------------------------------------------------------- shared full-res background
def prepare_full():
    ref = Image.open(REF).convert('RGB')
    arr = np.array(ref).astype('float32')
    erase = [  # (x0,y0,x1,y1) in reference px: every live value / weather icon / old labels
        (132, 360, 212, 415), (1035, 372, 1130, 428), (72, 568, 190, 625),
        (100, 770, 205, 828), (1030, 778, 1160, 832), (525, 736, 730, 772),
        (480, 774, 770, 814), (318, 822, 825, 995), (852, 860, 948, 932),
        (850, 934, 925, 985), (495, 1032, 600, 1082), (765, 1030, 845, 1082),
        (760, 1082, 855, 1110), (676, 1036, 752, 1104),
        (1085, 520, 1180, 600), (1055, 610, 1205, 648),  # WORKOUT icon + label
        (115, 712, 200, 772), (120, 830, 190, 865),  # distance pin icon + KM label
    ]
    icon_crop = ref.crop((1085, 520, 1180, 600))
    mask = np.ones(arr.shape[:2], 'float32')
    for x0, y0, x1, y1 in erase:
        mask[y0:y1, x0:x1] = 0
    # normalized convolution: fill holes with blurred surroundings
    num = Image.fromarray((arr * mask[..., None]).astype('uint8'))
    fill = np.zeros_like(arr)
    for sigma in (6, 14, 30):
        nb = np.array(num.filter(ImageFilter.GaussianBlur(sigma))).astype('float32')
        mb = np.array(Image.fromarray((mask * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(sigma))).astype('float32')[..., None] / 255
        est = nb / np.maximum(mb, 1e-3)
        fill = np.where((mb > 0.15) & (fill.sum(-1, keepdims=True) == 0), est, fill)
    res = np.where(mask[..., None] > 0, arr, fill)
    full = Image.fromarray(res.clip(0, 255).astype('uint8'))
    full.paste(icon_crop, (1085, 506))  # icon moved up to make room for the live PAI value
    return full, ref


def app_icon(ref):
    r = ref.crop((350, 215, 880, 745)).resize((240, 240), Image.LANCZOS)
    m = Image.new('L', (240, 240), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 239, 239), fill=255)
    ic = Image.new('RGBA', (248, 248), (0, 0, 0, 0))
    ic.paste(r, (4, 4), m)
    return ic


def wicon(kind):
    im = Image.new('RGBA', (112, 96), (0, 0, 0, 0))  # drawn 4x
    d = ImageDraw.Draw(im)

    def sun(cx, cy, r):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
        for k in range(8):
            a = k * math.pi / 4
            d.line((cx + math.cos(a) * (r + 6), cy + math.sin(a) * (r + 6), cx + math.cos(a) * (r + 14), cy + math.sin(a) * (r + 14)), fill=WHITE, width=5)

    def cloud(ox=0, oy=0):
        d.ellipse((14 + ox, 40 + oy, 54 + ox, 80 + oy), fill=WHITE)
        d.ellipse((34 + ox, 26 + oy, 78 + ox, 70 + oy), fill=WHITE)
        d.ellipse((58 + ox, 42 + oy, 98 + ox, 80 + oy), fill=WHITE)
        d.rectangle((34 + ox, 50 + oy, 78 + ox, 80 + oy), fill=WHITE)
    if kind == 'sun':
        sun(56, 48, 22)
    elif kind == 'partly':
        sun(70, 32, 14); cloud(-4, 6)
    elif kind == 'cloud':
        cloud(0, -4)
    elif kind in ('rain', 'storm', 'snow'):
        cloud(0, -14)
        for x in (30, 52, 74):
            if kind == 'snow':
                d.ellipse((x - 4, 74, x + 4, 82), fill=WHITE)
            else:
                d.line((x, 72, x - 8, 90), fill=WHITE, width=5)
        if kind == 'storm':
            d.polygon([(58, 62), (44, 86), (56, 84), (50, 96), (70, 72), (58, 74)], fill=RED)
    elif kind == 'fog':
        for y in (34, 52, 70):
            d.line((16, y, 96, y), fill=WHITE, width=7)
    return im


# index order of data_type.WEATHER_CURRENT is NOT verified; adjust after checking on a real watch
WEATHER_MAP = (['partly', 'rain', 'snow', 'storm', 'storm', 'rain'] + ['rain'] * 7 + ['snow'] * 5 +
               ['fog'] * 7 + ['cloud', 'cloud', 'sun', 'cloud'])
assert len(WEATHER_MAP) == 29


# ---------------------------------------------------------------- one device
def build(name, full, ref):
    W, H = map(int, name.split('-')[0].split('x'))
    K = W / 466
    oy = (H - W) // 2
    out = os.path.join(ROOT, 'assets', name)
    os.makedirs(out, exist_ok=True)

    def sc(v):  # must equal s() in index.js
        return max(1, int(v * K + 0.5))

    def save(im, n):
        im.save(os.path.join(out, n))

    def fnt(size, var='SemiBold SemiCondensed'):
        return font(max(6, int(size * K + 0.5)), var)
    S_ = W / 1254

    # ---- normal background
    sq = full.resize((W, W), Image.LANCZOS)
    lab = text_img('WEATHER', fnt(9), SOFT_RED, 1.6 * K, sc(12))
    sq.paste(lab, (int(305 * K - lab.width / 2), int(1096 * S_ - lab.height / 2)), lab)
    lab = text_img('PAI', fnt(10), SOFT_RED, 2.2 * K, sc(12))
    sq.paste(lab, (int(1130 * S_ - lab.width / 2), int(660 * S_ - lab.height / 2)), lab)
    lab = text_img('CHARGE', fnt(10), SOFT_RED, 2.0 * K, sc(12))
    sq.paste(lab, (int(155 * S_ - lab.width / 2), int(846 * S_ - lab.height / 2)), lab)
    k8 = 8  # BioCharge icon (ring + bolt), drawn 8x
    ic = Image.new('RGBA', (28 * k8, 28 * k8), (0, 0, 0, 0))
    d = ImageDraw.Draw(ic)
    d.ellipse((2 * k8, 2 * k8, 26 * k8, 26 * k8), outline=RED, width=2 * k8)
    d.polygon([(15 * k8, 6 * k8), (8 * k8, 15.5 * k8), (13 * k8, 15.5 * k8), (11.5 * k8, 22 * k8), (19 * k8, 12 * k8), (14 * k8, 12 * k8)], fill=RED)
    ic = ic.resize((sc(28), sc(28)), Image.LANCZOS)
    sq.paste(ic, (int(153 * S_ - ic.width / 2), int(742 * S_ - ic.height / 2)), ic)
    circ = Image.new('L', (W, W), 0)
    ImageDraw.Draw(circ).ellipse((0, 0, W - 1, W - 1), fill=255)
    sq = Image.composite(sq, Image.new('RGB', (W, W), 0), circ)
    canvas = Image.new('RGB', (W, H), 0)
    canvas.paste(sq, (0, oy))
    canvas.save(os.path.join(out, 'bg.png'))

    # ---- time digits
    fb = fit_zepp(sc(60))
    for i in range(10):
        save(glyph(str(i), fb, sc(40), sc(62), RED, dist=True), f'time_{i}.png')
    save(glyph(':', fb, sc(22), sc(62), RED, dist=True), 'colon.png')
    fs = fit_zepp(sc(22))
    for i in range(10):
        save(glyph(str(i), fs, sc(15), sc(26), RED), f'sec_{i}.png')
    for t in ('AM', 'PM'):
        save(text_img(t, fnt(15, 'Bold Condensed'), RED, 1.5 * K, sc(15), sc(24)), f'{t.lower()}.png')

    # ---- stat digits (white)
    fd = fit_zepp(sc(15))
    for i in range(10):
        save(glyph(str(i), fd, sc(11), sc(20), WHITE), f'stat_{i}.png')
    for ch, n, w in (('.', 'dot', 6), ('-', 'minus', 10), ('%', 'pct', 14), ('°', 'deg', 9)):
        save(glyph(ch, fd, sc(w), sc(20), WHITE, baseline=True), f'stat_{n}.png')

    # ---- date
    fdt = fit_zepp(sc(10))
    for i in range(10):
        save(glyph(str(i), fdt, sc(8), sc(14), WHITE), f'date_{i}.png')
    months = 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()
    weeks = 'MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY SATURDAY SUNDAY'.split()
    for i, m in enumerate(months):
        save(text_img(m, fnt(13, 'Bold SemiCondensed'), WHITE, 2.5 * K, sc(14), sc(32)), f'month_{i}.png')
    for i, w in enumerate(weeks):
        save(text_img(w, fnt(14, 'Bold SemiCondensed'), SOFT_RED, 3 * K, sc(16), sc(100)), f'week_{i}.png')

    # ---- weather icons
    for i, kind in enumerate(WEATHER_MAP):
        save(wicon(kind).resize((sc(28), sc(24)), Image.LANCZOS), f'w_{i}.png')

    # ---- AOD set: pure white on black, kept small (< 10% lit pixels), no seconds
    fa = fit_zepp(sc(46))
    for i in range(10):
        save(glyph(str(i), fa, sc(32), sc(50), PURE), f'aod_time_{i}.png')
    save(glyph(':', fa, sc(14), sc(50), PURE), 'aod_colon.png')
    fas = fit_zepp(sc(14))
    for i in range(10):
        save(glyph(str(i), fas, sc(10), sc(18), PURE), f'aod_s_{i}.png')
    save(glyph('%', fas, sc(13), sc(18), PURE, baseline=True), 'aod_s_pct.png')
    for i, m in enumerate(months):
        save(text_img(m, fnt(12, 'Bold SemiCondensed'), PURE, 2 * K, sc(14), sc(32)), f'aod_month_{i}.png')
    for i, w in enumerate(weeks):
        save(text_img(w, fnt(12, 'Bold SemiCondensed'), PURE, 2.5 * K, sc(14), sc(100)), f'aod_week_{i}.png')

    # ---- misc
    save(Image.new('RGBA', (sc(66), sc(66)), (0, 0, 0, 0)), 'btn.png')  # invisible tap area over the PAI panel
    save(app_icon(ref), 'icon.png')  # 248x248 circle, 4px transparent margin


if __name__ == '__main__':
    full, ref = prepare_full()
    for t in TARGETS:
        build(t, full, ref)
        print('ok', t, len(os.listdir(os.path.join(ROOT, 'assets', t))), 'files')
