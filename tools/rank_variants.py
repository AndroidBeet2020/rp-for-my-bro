"""Preview variants for rank (group) icons: plate styles built from the existing letter masks.
python3 -I tools/rank_variants.py OUT.png"""
import os, sys
import colorsys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANK = os.path.join(ROOT, 'assets/icons/textures/rank')
def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
def load(n):
    im = Image.open(os.path.join(RANK, n + '.png')).convert('RGBA'); W = im.width
    mask = {(x, y) for y in range(7) for x in range(W) if im.getpixel((x, y))[:3] == (255, 255, 255) and im.getpixel((x, y))[3]}
    cols = [im.getpixel((x, y))[:3] for y in range(1, 6) for x in range(W) if (x, y) not in mask and im.getpixel((x, y))[3]]
    cols = [c for c in cols if sum(c) > 300] or cols
    mid = tuple(round(sum(c[i] for c in cols) / len(cols)) for i in range(3))   # mean plate tone
    base = mix(mid, (0, 0, 0), .12)
    dark = mix(mid, (0, 0, 0), .42)
    return W, mask, mid, base, dark
def plate_cells(W, chamfer=True):
    s = {(x, y) for y in range(7) for x in range(W)}
    if chamfer: s -= {(0, 0), (W - 1, 0), (0, 6), (W - 1, 6)}
    return s
def juicy(c, k=1.0):
    h, s, v = colorsys.rgb_to_hsv(*[x / 255 for x in c])
    if s > .18: s = min(1, s * 1.18 * k + .06); v = min(1, v * 1.03 + .02)
    return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, s, v))
def var_a(n, mid_override=None):     # soft: vertical gradient, light rim top-left, darker bottom, letters white + short shadow; saturated colours
    W, mask, mid, base, dark = load(n); out = Image.new('RGBA', (W, 7), (0, 0, 0, 0)); px = out.load()
    mid = mid_override if mid_override else juicy(mid, 1.1)
    h, s, v = colorsys.rgb_to_hsv(*[x / 255 for x in mid]); grey = s < .18
    base = tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, min(1, s * 1.05), v * .9))
    dark = tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h - (0 if grey else .008), min(1, s + (0 if grey else .12)), v * .6))
    top = mix(mid, (255, 255, 255), .1)
    for (x, y) in plate_cells(W):
        t = y / 6
        c = mix(top, base, min(1, t * 1.8)) if t < .55 else mix(base, dark, (t - .55) / .45)
        if x == 0: c = mix(c, (255, 255, 255), .08)
        px[x, y] = c + (255,)
    for (x, y) in mask:
        if x + 1 < W and y + 1 < 7 and (x + 1, y + 1) not in mask: px[x + 1, y + 1] = mix(dark, (0, 0, 0), .25) + (255,)
    for (x, y) in mask: px[x, y] = (255, 255, 255, 255)
    return out
def var_b(n):     # flat: solid body, 1px darker bottom row, chamfered corners, white letters (like the scoreboard bar)
    W, mask, mid, base, dark = load(n); out = Image.new('RGBA', (W, 7), (0, 0, 0, 0)); px = out.load()
    body = mix(mid, (0, 0, 0), .06)
    for (x, y) in plate_cells(W):
        px[x, y] = (dark if y == 6 else body) + (255,)
    for (x, y) in mask: px[x, y] = (255, 255, 255, 255)
    return out
def var_c(n):     # no plate: letters in rank colour, dark shadow below-right
    W, mask, mid, base, dark = load(n); out = Image.new('RGBA', (W, 7), (0, 0, 0, 0)); px = out.load()
    for (x, y) in mask:
        if x + 1 < W and y + 1 < 7: px[x + 1, y + 1] = mix(dark, (0, 0, 0), .45) + (255,)
    for (x, y) in mask: px[x, y] = mix(mid, (255, 255, 255), .12) + (255,)
    return out

import colorsys
def hsv(c): return colorsys.rgb_to_hsv(*[v / 255 for v in c])
def rgb(h, s, v): return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h % 1, max(0, min(1, s)), max(0, min(1, v))))
def pal(mid):
    h, s, v = hsv(mid); grey = s < .18
    k = 0 if grey else 1
    return dict(
        hi=rgb(h, s * .55, min(1, v + .08)),
        lt=rgb(h, s * .9 + .05 * k, min(1, v + .04)),
        md=rgb(h, min(1, s * 1.08 + .08 * k), v * .97),
        dk=rgb(h - .01 * k, min(1, s * 1.1 + .14 * k), v * .66),
        ol=rgb(h - .015 * k, min(1, s * 1.1 + .2 * k), v * .36),
    )
def sep_col(n, W, mask):
    im = Image.open(os.path.join(RANK, n + '.png')).convert('RGBA'); best = None
    for x in range(3, min(W - 3, 12)):
        col = [im.getpixel((x, y))[:3] for y in range(1, 6)]
        if all((x, y) not in mask for y in range(1, 6)) and all(sum(c) < 270 for c in col): return x
    return None
def build(n, style):
    W, mask, mid, _, _ = load(n); P = pal(mid); sx = sep_col(n, W, mask)
    out = Image.new('RGBA', (W, 7), (0, 0, 0, 0)); px = out.load()
    for y in range(7):
        for x in range(W):
            if (x in (0, W - 1)) and y in (0, 6): continue
            edge = x in (0, W - 1) or y in (0, 6)
            if edge: px[x, y] = P['ol'] + (255,); continue
            t = (y - 1) / 4
            c = mix(P['lt'], P['md'], t * 1.4) if t < .7 else mix(P['md'], P['dk'], (t - .7) / .3)
            if style == 'gloss' and y == 1: c = P['hi']
            if style == 'two' and sx is not None and x < sx: c = mix(c, P['dk'], .35)
            if style == 'dark':
                c = mix(P['ol'], P['dk'], .55 - .25 * t)
            px[x, y] = c + (255,)
    if style == 'dark':      # coloured outline on a dark body
        for y in range(7):
            for x in range(W):
                if (x in (0, W - 1)) and y in (0, 6): continue
                if x in (0, W - 1) or y in (0, 6): px[x, y] = P['md'] + (255,)
    if sx is not None:
        for y in range(1, 6): px[sx, y] = (P['ol'] if style != 'dark' else P['md']) + (255,)
    lc = (255, 255, 255) if style != 'dark' else mix(P['lt'], (255, 255, 255), .55)
    for (x, y) in mask:
        if x + 1 < W - 1 and y + 1 < 6 and (x + 1, y + 1) not in mask: px[x + 1, y + 1] = mix(P['dk'], P['ol'], .4) + (255,)
    for (x, y) in mask: px[x, y] = lc + (255,)
    return out
VARS = [('1 обводка', lambda n: build(n, 'plain')), ('2 глянец', lambda n: build(n, 'gloss')),
        ('3 два тона', lambda n: build(n, 'two')), ('4 тёмная', lambda n: build(n, 'dark'))]

def var_a_sep(n, mid_override=None):
    """A + dark '|' separator between icon and text (taken from the original: the dark column inside the plate)."""
    W, mask, mid, base, dark = load(n); out = var_a(n, mid_override); px = out.load(); sx = sep_col(n, W, mask)
    if sx is not None:
        sepc = mix(mid_override or juicy(mid, 1.1), (0, 0, 0), .68)
        for y in range(1, 6): px[sx, y] = sepc + (255,)
    return out, sx
if __name__ == '__main__':
    names = ['default','strannik','iskatel','hranitel','providets','arhont','astral','titan','gertsog','knyaz','imperator','sponsor','winter','diablo','rabbit','helper','dhelper','moder','kurator','mediacurator','media','yt','tt','admin','owner']
    CW, CH, PER = 420, 50, 3
    rows = (len(names) + PER - 1) // PER
    sheet = Image.new('RGBA', (PER * CW + 20, rows * CH * 2 + 20), (44, 44, 48, 255))
    miss = []
    for k, n in enumerate(names):
        old = Image.open(os.path.join(RANK, n + '.png')).convert('RGBA'); new, sx = var_a_sep(n)
        if sx is None: miss.append(n)
        x = 10 + (k % PER) * CW; y = 10 + (k // PER) * CH * 2
        for j, im in enumerate((old, new)):
            b = im.resize((im.width * 6, im.height * 6), Image.NEAREST); sheet.paste(b, (x, y + j * 46), b)
    print('no separator found:', miss)
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else '/tmp/rank_var.png')
