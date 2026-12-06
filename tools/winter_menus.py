#!/usr/bin/env python3
"""StormRise: фоны меню зимнего ивента (namespace stormwinter) на обычной рамке StormRise.

Основа — общая рамка gui/common/frame_rN.png (как у /free, /menu): тучи с молниями,
кремовое тело; поверх — тёмная плашка под заголовок плагина, утопленные слоты,
плитки с фаской и градиентом, гирлянды и снег только внутри меню.
Инвентарь игрока не рисуется — он ванильный, как во всех меню сервера.

Геометрия: ширина глифа 176 (смещения в заголовке плагина не меняются),
верх текстуры = 23 px над верхом GUI (ascent 36, как у frame_rN), высота 41 + 18*N.
Клетки сундука: x = 7 + 18*c, y = 40 + 18*r (рамка ячейки 18x18) — те же места,
что у старых фонов, поэтому конфиги плагина не трогаем.

python3 -I tools/winter_menus.py                # перезаписать фоны
python3 -I tools/winter_menus.py --out DIR      # записать в другую папку
"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import tilekit as T
from tilekit import shade, mix, OUT, Ico, rect, ell, poly, line
import pixfont as pf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUI = os.path.join(ROOT, 'assets/stormwinter/textures/gui')

# ---------------------------------------------------------------- палитра (из frame_r6 / header шопа)
O = (0x20, 0x18, 0x27)            # обводка
P_HI = (0xEA, 0xE1, 0xCF)         # свет рамки
P = (0xDD, 0xCF, 0xC0)            # панель
P_MID = (0xCE, 0xC4, 0xB7)
P_SH = (0xA2, 0x9B, 0x99)         # тень рамки
P_DK = (0x88, 0x7A, 0x78)
H_BG = (0x38, 0x37, 0x43)         # плашка заголовка
H_RIM = (0x66, 0x5D, 0x61)
H_RIM2 = (0x77, 0x70, 0x77)
H_LO = (0x30, 0x2D, 0x3B)
TXT = (0xFF, 0xF1, 0xD7)
TXT_SH = (0x28, 0x24, 0x31)
SNOW = (0xF7, 0xFB, 0xFF); SNOW2 = (0xD5, 0xE4, 0xEA); SNOW3 = (0xB5, 0xCA, 0xDB); SNOW4 = (0x86, 0xA0, 0xBE)
# слот: утопленная клетка в тёплом сером
S_TL = (0x5E, 0x52, 0x58); S_BR = (0xF6, 0xEF, 0xE2); S_IN = (0xA6, 0x99, 0x8E); S_IN2 = (0x8F, 0x83, 0x7C)
# цвета плиток
RED = (0xC4, 0x4C, 0x52); GREEN = (0x45, 0x9A, 0x5E); ICE = (0x5C, 0x8F, 0xCF); VIOLET = (0x86, 0x66, 0xC4)
GOLD = (0xE2, 0xA8, 0x3E); WOOD = (0x9A, 0x63, 0x3C); WOOD_D = (0x6E, 0x42, 0x28); TEAL = (0x3F, 0x9C, 0xA6)
PLUM = (0x8E, 0x4F, 0x86); AMBER = (0xC9, 0x86, 0x3A)
BULBS = [(0xE8, 0x55, 0x55), (0xF2, 0xC2, 0x3E), (0x6F, 0xC8, 0xEE), (0x5C, 0xC0, 0x72), (0xB5, 0x8A, 0xF0)]


def cx(c): return 7 + 18 * c
TOP = 23                       # строка текстуры = верх GUI
def cy(r): return TOP + 17 + 18 * r


class Cv:
    def __init__(s, w, h):
        s.im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); s.px = s.im.load(); s.w, s.h = w, h

    def put(s, x, y, c, a=255):
        if 0 <= x < s.w and 0 <= y < s.h:
            if a >= 255: s.px[x, y] = tuple(c[:3]) + (255,)
            else:
                r, g, b, al = s.px[x, y]
                t = a / 255; s.px[x, y] = (int(r + (c[0] - r) * t), int(g + (c[1] - g) * t), int(b + (c[2] - b) * t), max(al, a))

    def get(s, x, y): return s.px[x, y]

    def fill(s, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w): s.put(i, j, c)

    def hline(s, x0, x1, y, c):
        for i in range(x0, x1 + 1): s.put(i, y, c)

    def vline(s, x, y0, y1, c):
        for j in range(y0, y1 + 1): s.put(x, j, c)

    def paste(s, im, x, y): s.im.alpha_composite(im, (x, y))


# ---------------------------------------------------------------- базовые элементы
def frame(cv, top=10):
    """кремовая рамка GUI: скруглённые углы, свет слева-сверху, тень справа-снизу"""
    w, h = cv.w, cv.h
    for y in range(top, h):
        for x in range(w):
            edge = x in (0, w - 1) or y in (top, h - 1)
            corner = (x in (0, w - 1)) and (y in (top, h - 1))
            if corner: continue
            if edge: cv.put(x, y, O); continue
            if (x in (1, w - 2)) and (y in (top + 1, h - 2)):
                cv.put(x, y, O); continue
            if x == 1 or y == top + 1: c = P_HI
            elif x == w - 2 or y == h - 2: c = P_SH
            elif x == 2 or y == top + 2: c = mix(P_HI, P, .5)
            elif x == w - 3 or y == h - 3: c = P_MID
            else: c = P
            cv.put(x, y, c)


def header_plate(cv, x0=4, x1=None, y0=12, y1=25):
    """тёмная плашка под заголовок меню (как header шопа)"""
    x1 = cv.w - 5 if x1 is None else x1
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x in (x0, x1)) and (y in (y0, y1)): continue
            if x in (x0, x1) or y in (y0, y1): c = O
            elif x == x0 + 1 or y == y0 + 1: c = H_RIM2 if y == y0 + 1 else H_RIM
            elif x == x1 - 1 or y == y1 - 1: c = H_RIM if y != y1 - 1 else shade(H_RIM, .85)
            elif y == y1 - 2: c = H_LO
            else: c = H_BG
            cv.put(x, y, c)


def snow_cap(cv, x0, x1, y, seed=1, hmax=3, out=True):
    """сугроб на верхней кромке: y — верхняя строка кромки; снег лежит над ней"""
    rnd = random.Random(seed * 131 + x0 * 7 + x1)
    hs = []
    hgt = rnd.randint(1, hmax)
    for x in range(x0, x1 + 1):
        if rnd.random() < .28: hgt = max(1, min(hmax, hgt + rnd.choice((-1, 1))))
        hs.append(hgt)
    hs[0] = hs[-1] = 1
    for i in range(1, len(hs) - 1):            # сгладить одиночные пики
        if hs[i] > hs[i - 1] + 1 and hs[i] > hs[i + 1] + 1: hs[i] -= 1
    for i, x in enumerate(range(x0, x1 + 1)):
        top = y - hs[i]
        for yy in range(top, y + 1):
            d = yy - top
            c = SNOW if d == 0 else (SNOW2 if yy < y else SNOW3)
            cv.put(x, yy, c)
        if out: cv.put(x, top - 1, O)
    if out:
        cv.put(x0 - 1, y - 1, O); cv.put(x0 - 1, y, O); cv.put(x1 + 1, y - 1, O); cv.put(x1 + 1, y, O)
    # бока: свисающая капля снега
    for x in (x0, x1):
        cv.put(x, y + 1, SNOW3)


def top_snow(cv, top=10, seed=3):
    """снег над рамкой: толстый сугроб вдоль всей верхней кромки"""
    rnd = random.Random(seed)
    w = cv.w
    hs = []; hgt = 5
    for x in range(1, w - 1):
        if rnd.random() < .3: hgt = max(3, min(8, hgt + rnd.choice((-1, 1))))
        hs.append(hgt)
    for i in range(2, len(hs) - 2):
        if hs[i] > max(hs[i - 1], hs[i + 1]) + 1: hs[i] -= 1
    hs[0] = hs[-1] = 2; hs[1] = hs[-2] = 3
    for i, x in enumerate(range(1, w - 1)):
        t = top + 1 - hs[i]
        cv.put(x, t - 1, O)
        for y in range(t, top + 2):
            d = y - t
            c = SNOW if d < 2 else (SNOW2 if y < top else SNOW3)
            cv.put(x, y, c)
        if (x * 7 + i) % 23 == 0: cv.put(x, t + 1, (0xFF, 0xFF, 0xFF))
    cv.put(0, top, O); cv.put(w - 1, top, O); cv.put(0, top + 1, O); cv.put(w - 1, top + 1, O)


def icicles(cv, x0, x1, y, seed=5, every=(4, 9), maxlen=4):
    rnd = random.Random(seed * 17 + x0)
    x = x0 + rnd.randint(1, 4)
    while x <= x1:
        n = rnd.randint(1, maxlen)
        for k in range(n):
            cv.put(x, y + k, SNOW if k == 0 else (SNOW2 if k < n - 1 else SNOW3))
        cv.put(x + 1, y, SNOW3)
        x += rnd.randint(*every)


def slot(cv, c, r=None, x=None, y=None, ring=None):
    """утопленная ячейка 18x18 под предмет; ring — цветная рамка-кант"""
    x = cx(c) if x is None else x; y = cy(r) if y is None else y
    for j in range(18):
        for i in range(18):
            if i == 0 or j == 0: col = S_TL
            elif i == 17 or j == 17: col = S_BR
            elif j == 1 or i == 1: col = S_IN2
            else: col = S_IN
            cv.put(x + i, y + j, col)
    cv.put(x, y + 17, mix(S_TL, S_BR, .5)); cv.put(x + 17, y, mix(S_TL, S_BR, .5))
    if ring:
        for i in range(-1, 19):
            for j in (-1, 18):
                cv.put(x + i, y + j, O)
        for j in range(-1, 19):
            for i in (-1, 18):
                cv.put(x + i, y + j, O)
        for i in range(18):
            cv.put(x + i, y, shade(ring, 1.25)); cv.put(x + i, y + 17, shade(ring, .7))
        for j in range(18):
            cv.put(x, y + j, shade(ring, 1.1)); cv.put(x + 17, y + j, shade(ring, .78))
        cv.put(x - 1, y - 1, (0, 0, 0)); cv.put(x + 18, y - 1, (0, 0, 0))
        cv.px[x - 1, y - 1] = (0, 0, 0, 0) if cv.get(x - 1, y - 2)[3] == 0 else cv.get(x - 1, y - 2)
        cv.put(x - 1, y - 1, P_SH); cv.put(x + 18, y - 1, P_SH); cv.put(x - 1, y + 18, P_SH); cv.put(x + 18, y + 18, P_SH)


def inventory(cv, n):
    top = 40 + 18 * n
    for k in range(3):
        for c in range(9): slot(cv, c, x=cx(c), y=top + 18 * k)
    for c in range(9): slot(cv, c, x=cx(c), y=top + 58)


def ctile(w, h, col, seed=0, stripes=False):
    """чистая плитка без зерна: тёмная обводка, скруглённые углы, кант света сверху-слева,
    тень справа-снизу, плавный вертикальный градиент (свет сверху)"""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); px = im.load()
    for y in range(h):
        for x in range(w):
            if (x in (0, w - 1)) and (y in (0, h - 1)): continue
            if x in (0, w - 1) or y in (0, h - 1): px[x, y] = O + (255,); continue
            if (x in (1, w - 2)) and (y in (1, h - 2)):
                c = shade(col, 1.0) if (x, y) in ((1, h - 2), (w - 2, 1)) else (shade(col, 1.3) if x == 1 else shade(col, .62))
                px[x, y] = c + (255,); continue
            t = (y - 2) / max(1, h - 5)
            c = T.ramp(col, 0.62 - 0.30 * t)
            if y == 1: c = T.ramp(col, .95)
            elif x == 1: c = T.ramp(col, .85)
            elif y == 2: c = T.ramp(col, .74)
            elif y == h - 2: c = shade(col, .6)
            elif x == w - 2: c = shade(col, .7)
            px[x, y] = c + (255,)
    if stripes and h >= 16:
        for x in range(2, w - 2): px[x, h - 3] = shade(col, .74) + (255,)
    return im


def tile(cv, x, y, w, h, col, seed=0, snow=True, stripes=False):
    cv.paste(ctile(w, h, col, seed=seed, stripes=stripes), x, y)
    if snow: snow_cap(cv, x + 1, x + w - 2, y, seed=seed + x, hmax=2, out=False)


def tile_cells(cv, c, r, wc, hc, col, seed=0, snow=True, pad=1):
    tile(cv, cx(c) + pad, cy(r) + pad, 18 * wc - 2 * pad, 18 * hc - 2 * pad, col, seed=seed, snow=snow)


def groove(cv, x0, x1, y):
    cv.hline(x0, x1, y, P_SH); cv.hline(x0, x1, y + 1, P_HI)


def flake(cv, x, y, c=P_SH, big=False):
    pts = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
    if big: pts += [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)]
    for a, b in pts: cv.put(x + a, y + b, c)


def garland(cv, x0, x1, y, seed=0, sag=3, period=16):
    """провод с лампочками: провисающая гирлянда между x0 и x1"""
    rnd = random.Random(seed)
    WIRE = (0x2F, 0x5A, 0x3A); WIRE2 = (0x1F, 0x3B, 0x27)
    pts = []
    for x in range(x0, x1 + 1):
        ph = ((x - x0) % period) / period
        yy = y + round(sag * math.sin(math.pi * ph))
        pts.append((x, yy))
        cv.put(x, yy, WIRE); cv.put(x, yy + 1, WIRE2)
    k = 0
    for i, (x, yy) in enumerate(pts):
        if (x - x0) % period == period // 2 and x0 + 3 < x < x1 - 3:
            col = BULBS[k % len(BULBS)]; k += 1
            # цоколь + лампа 3x4 с бликом
            cv.put(x, yy + 2, (0x55, 0x55, 0x5E))
            for j in range(3):
                for a in (-1, 0, 1):
                    if j == 2 and a != 0: continue
                    cv.put(x + a, yy + 3 + j, col if not (a == -1 and j == 0) else shade(col, 1.35))
            cv.put(x + 1, yy + 3, shade(col, .78)); cv.put(x + 1, yy + 4, shade(col, .7))
            cv.put(x, yy + 6, shade(col, .55))
            # мягкое свечение
            for a, b in ((-2, 4), (2, 4), (0, 7)):
                cv.put(x + a, yy + b, col, 70)


def text_plate(cv, text, x0, x1, y, col=H_BG, txt=TXT):
    """плашка-подпись на 11px высоты с жирным текстом pixfont"""
    w, pts = pf.text_bitmap(text)
    h = 13
    for j in range(h):
        for i in range(x0, x1 + 1):
            yy = y + j
            if (i in (x0, x1)) and (j in (0, h - 1)): continue
            if i in (x0, x1) or j in (0, h - 1): c = O
            elif j == 1: c = shade(col, 1.45)
            elif i == x0 + 1: c = shade(col, 1.3)
            elif j == h - 2 or i == x1 - 1: c = shade(col, .78)
            else: c = col
            cv.put(i, yy, c)
    tx = x0 + (x1 - x0 + 1 - w) // 2; ty = y + 3
    for (a, b) in pts: cv.put(tx + a + 1, ty + b + 1, shade(col, .55))
    for (a, b) in pts: cv.put(tx + a, ty + b, txt)
    # заклёпки
    cv.put(x0 + 2, y + 6, shade(col, 1.6)); cv.put(x1 - 2, y + 6, shade(col, 1.6))


def put_ico(cv, ico, x, y):
    cv.paste(ico.im if hasattr(ico, 'im') else ico, x, y)


# ---------------------------------------------------------------- мелкие иконки для плашек
def i_flake(n=12, c=(0xBF, 0xE6, 0xFF)):
    i = Ico(n); m = n // 2
    pts = set()
    for k in range(-4, 5):
        pts |= {(m + k, m), (m, m + k)}
    for k in range(-3, 4):
        pts |= {(m + k, m + k), (m + k, m - k)}
    for a, b in ((-4, -1), (-4, 1), (4, -1), (4, 1), (-1, -4), (1, -4), (-1, 4), (1, 4)):
        pts.add((m + a, m + b))
    i.shape(pts, c, flat=True); i.put(m, m, (255, 255, 255)); return i


def i_crown(n=12):
    i = Ico(n)
    pts = rect(1, 5, 10, 4) | {(1, 2), (1, 3), (1, 4), (3, 4), (4, 3), (5, 2), (6, 2), (7, 3), (8, 4), (10, 2), (10, 3), (10, 4), (5, 3), (6, 3), (5, 4), (6, 4), (4, 4), (7, 4)}
    i.shape(pts, GOLD)
    i.put(5, 6, (0xE8, 0x55, 0x55)); i.put(6, 6, (0xE8, 0x55, 0x55)); i.put(2, 6, (0x6F, 0xC8, 0xEE)); i.put(9, 6, (0x6F, 0xC8, 0xEE))
    return i


def i_sun(n=12):
    i = Ico(n)
    i.shape(ell(5.5, 5.5, 3, 3), (0xF6, 0xC0, 0x3E))
    for a, b in ((5, 0), (6, 0), (5, 11), (6, 11), (0, 5), (0, 6), (11, 5), (11, 6), (1, 1), (10, 1), (1, 10), (10, 10)):
        i.put(a, b, (0xF8, 0xD6, 0x6A))
    return i


def i_moon(n=12):
    i = Ico(n)
    m = ell(5.5, 5.5, 4, 4) - ell(7.5, 4, 3.3, 3.3)
    i.shape(m, (0xC9, 0xB4, 0xFF))
    i.put(9, 8, (0xFF, 0xF1, 0xD7)); i.put(10, 3, (0xFF, 0xF1, 0xD7))
    return i


def i_star(n=11, c=GOLD):
    i = Ico(n)
    pts = poly([(5, 0), (6, 3), (10, 4), (7, 6), (8, 10), (5, 8), (2, 10), (3, 6), (0, 4), (4, 3)])
    i.shape(pts, c); return i


def badge(cv, c, r, ico, col):
    """плитка-значок в одну клетку (не слот)"""
    tile(cv, cx(c) + 1, cy(r) + 1, 16, 16, col, seed=c * 7 + r, snow=False)
    n = ico.n; cv.paste(ico.im, cx(c) + 1 + (16 - n) // 2, cy(r) + 1 + (16 - n) // 2)


# ---------------------------------------------------------------- база меню
FRAMES = os.path.join(ROOT, 'assets/stormrise/textures/gui/common')


def house_frame(n):
    """frame_rN (188 px, тело 176 px в столбцах 6..181) -> 176 px.
    Тело берём как есть; полосу туч (строки 0..18), которая выступает на 6 px
    с каждой стороны, ужимаем, вынимая по 6 однотонных столбцов из левой и правой балки."""
    src = Image.open(os.path.join(FRAMES, f'frame_r{n}.png')).convert('RGBA')
    W, H = src.size; sp = src.load()
    out = Image.new('RGBA', (176, H), (0, 0, 0, 0)); op = out.load()
    BAND = 19
    def coldiff(x):
        return sum(sum(abs(a - b) for a, b in zip(sp[x, y], sp[x - 1, y])) for y in range(BAND))
    def pick(lo, hi):
        cand = [x for x in range(lo, hi) if all(sp[x, y][3] == 0 for y in range(0, 11))]
        cand.sort(key=coldiff)
        chosen = []
        for x in cand:
            if all(abs(x - c) > 2 for c in chosen): chosen.append(x)
            if len(chosen) == 6: break
        return set(chosen)
    drop = pick(30, 68) | pick(122, 160)
    keep = [x for x in range(W) if x not in drop]
    assert len(keep) == 176
    for y in range(H):
        for i in range(176):
            sx = keep[i] if y < BAND else i + 6
            op[i, y] = sp[sx, y]
    return out


def _is_cloud(c):
    r, g, b = c
    return b > r + 18 and b >= g


def _is_bolt(c):
    r, g, b = c
    return r > 230 and g > 190 and b < 210 and r - b > 40


def snowy_frame(n):
    """снежный вариант обычной рамки: тучи -> снежные, молнии -> снежинки,
    искры -> снежинки, снег на балках и углах"""
    im = house_frame(n); px = im.load(); W, H = im.size
    BAND = 19
    # 1) компоненты непрозрачных пикселей в полосе (для искр и туч)
    seen = set(); comps = []
    for y in range(BAND):
        for x in range(W):
            if px[x, y][3] == 0 or (x, y) in seen: continue
            st = [(x, y)]; seen.add((x, y)); comp = []
            while st:
                a, b = st.pop(); comp.append((a, b))
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (a + da, b + db)
                    if 0 <= q[0] < W and 0 <= q[1] < BAND and q not in seen and px[q][3]:
                        seen.add(q); st.append(q)
            comps.append(comp)
    sparks = [c for c in comps if max(p[1] for p in c) <= 12 and len(c) <= 30
              and not any(_is_cloud(px[p][:3]) for p in c)]
    # 2) тучи: перекрасить в снег по яркости, молнию — в снежинку
    SNOWR = [(0x9C, 0xB6, 0xCF), (0xB8, 0xCD, 0xDF), (0xD2, 0xE1, 0xEC), (0xE8, 0xF0, 0xF6), (0xFA, 0xFC, 0xFF)]
    # тучи: компоненты по «облачным» пикселям; молния — всё светлое не-облачное внутри их рамки
    cseen = set(); boxes = []
    for y in range(BAND):
        for x in range(W):
            if (x, y) in cseen or not px[x, y][3] or not _is_cloud(px[x, y][:3]): continue
            st = [(x, y)]; cseen.add((x, y)); comp = []
            while st:
                a_, b_ = st.pop(); comp.append((a_, b_))
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (a_ + da, b_ + db)
                    if 0 <= q[0] < W and 0 <= q[1] < BAND and q not in cseen and px[q][3] and _is_cloud(px[q][:3]):
                        cseen.add(q); st.append(q)
            if len(comp) > 40:
                xs = [p[0] for p in comp]; ys = [p[1] for p in comp]
                boxes.append((min(xs), min(ys), max(xs), max(ys)))
    bolts = []
    for (x0, y0, x1, y1) in boxes:
        for y in range(y0 + 2, y1 - 1):
            for x in range(x0 + 3, x1 - 2):
                r, g, b, a = px[x, y]
                if a and not _is_cloud((r, g, b)): bolts.append((x, y))
    for y in range(BAND):
        for x in range(W):
            c = px[x, y]
            if not c[3]: continue
            if _is_cloud(c[:3]):
                l = (c[0] * 3 + c[1] * 6 + c[2]) / 10
                k = max(0, min(4, int((l - 70) / 28)))
                px[x, y] = SNOWR[k] + (255,)
    # молния -> заливка снегом, потом снежинка
    groups = []
    for p in bolts:
        for g in groups:
            if any(abs(p[0] - q[0]) <= 3 and abs(p[1] - q[1]) <= 3 for q in g): g.append(p); break
        else: groups.append([p])
    ICEC = (0x5E, 0x9E, 0xD6); ICEL = (0x9F, 0xD4, 0xF5)
    for g in groups:
        for (x, y) in g: px[x, y] = SNOWR[3] + (255,)
        mx = round(sum(p[0] for p in g) / len(g)); my = round(sum(p[1] for p in g) / len(g))
        big = len(g) > 14
        R = 3 if big else 2
        pts = {(mx + k, my) for k in range(-R, R + 1)} | {(mx, my + k) for k in range(-R, R + 1)}
        if big: pts |= {(mx + k, my + k) for k in (-2, -1, 1, 2)} | {(mx + k, my - k) for k in (-2, -1, 1, 2)}
        else: pts |= {(mx - 1, my - 1), (mx + 1, my + 1), (mx - 1, my + 1), (mx + 1, my - 1)}
        for (x, y) in pts:
            if 0 <= x < W and 0 <= y < H: px[x, y] = (ICEC if (x - mx) + (y - my) > 0 else ICEL) + (255,)
        px[mx, my] = (255, 255, 255, 255)
    # 3) искры -> снежинки (крестик 3x3, белый с голубым)
    for c in sparks:
        for p in c: px[p] = (0, 0, 0, 0)
        mx = round(sum(p[0] for p in c) / len(c)); my = round(sum(p[1] for p in c) / len(c))
        if len(c) >= 6:
            for a, b in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                px[mx + a, my + b] = ((255, 255, 255) if (a, b) == (0, 0) else (0xC8, 0xE4, 0xF8)) + (255,)
        else:
            px[mx, my] = (0xE6, 0xF4, 0xFF, 255)
    return im


def snow_on_band(cv):
    """шапки снега на балках и углах рамки: снег ложится на верхнюю кромку
    каждого тёплого (деревянного) столбца, если над ним пусто"""
    W = cv.w; BAND = 22
    rnd = random.Random(77)
    tops = {}
    for x in range(W):
        for y in range(BAND):
            c = cv.get(x, y)
            if not c[3]: continue
            dark = (c[0] * 3 + c[1] * 6 + c[2]) / 10 < 70
            if dark:
                nxt = cv.get(x, y + 1)
                if nxt[3] and nxt[0] > nxt[2] + 25 and not _is_cloud(nxt[:3]): tops[x] = y - 1
            elif c[0] > c[2] + 25 and not _is_cloud(c[:3]): tops[x] = y - 1
            break
    xs = sorted(tops)
    runs = []
    for x in xs:
        if runs and x <= runs[-1][-1] + 3 and abs(tops[x] - tops[runs[-1][-1]]) <= 1:
            for g in range(runs[-1][-1] + 1, x): tops[g] = tops[runs[-1][-1]]; runs[-1].append(g)
            runs[-1].append(x)
        else: runs.append([x])
    SOUT = (0x5E, 0x6F, 0x88)
    for run in runs:
        if len(run) < 4: continue
        h = 1
        for i, x in enumerate(run):
            if 0 < i < len(run) - 1 and rnd.random() < .25: h = max(1, min(2, h + rnd.choice((-1, 1))))
            hh = 1 if i in (0, len(run) - 1) else h
            y = tops[x]
            for k in range(hh + 1):
                cv.put(x, y - k, (0xFA, 0xFC, 0xFF) if k == hh else ((0xE3, 0xEE, 0xF5) if k else (0xC4, 0xD7, 0xE6)))
            cv.put(x, y - hh - 1, SOUT)
        cv.put(run[0] - 1, tops[run[0]], SOUT); cv.put(run[-1] + 1, tops[run[-1]], SOUT)


def bottom_drifts(cv, seed=11):
    """сугробы на нижней кромке панели: ложатся только там, где над кромкой пусто
    (не на слоты и плитки). Снег — часть рамки, как шапки на балках сверху."""
    import math
    rnd = random.Random(seed)
    floor = cv.h - 6                                   # последняя строка панели перед скосом рамки
    free = [all(cv.get(x, y)[:3] == P for y in range(floor - 7, floor + 1)) for x in range(cv.w)]
    spans, x = [], 4
    while x < cv.w - 4:
        if free[x]:
            x0 = x
            while x < cv.w - 4 and free[x]: x += 1
            spans.append((x0, x - 1))
        else: x += 1
    edge = mix(P, SNOW4, .55)
    for x0, x1 in spans:
        if x1 - x0 + 1 < 8: continue
        x0 += 1; x1 -= 1                               # зазор до соседних слотов
        n = x1 - x0 + 1
        hmax = 6 if n >= 24 else (5 if n >= 14 else 4)
        hs = []
        for i in range(n):
            b = math.sin(math.pi * (i + .5) / n) ** .7
            hs.append(max(1, min(hmax, round(1 + (hmax - 1) * b + rnd.choice((-.4, 0, 0, .4))))))
        for i in range(1, n - 1):                      # сгладить одиночные скачки
            if abs(hs[i] - hs[i - 1]) > 1 and abs(hs[i] - hs[i + 1]) > 1: hs[i] = (hs[i - 1] + hs[i + 1]) // 2
        for i, x in enumerate(range(x0, x1 + 1)):
            top = floor - hs[i] + 1
            for y in range(top, floor + 1):
                d = y - top
                cv.put(x, y, SNOW if d == 0 else (SNOW2 if y < floor - 1 else SNOW3))
            cv.put(x, top - 1, edge)
            if hs[i] >= 3 and (x * 5 + i) % 6 == 0: cv.put(x, top, (0xFF, 0xFF, 0xFF))
        cv.put(x0 - 1, floor, edge); cv.put(x1 + 1, floor, edge)


def base(h, n, title=True):
    cv = Cv(176, 41 + 18 * n)
    cv.paste(snowy_frame(n), 0, 0)
    snow_on_band(cv)
    return cv


def sprinkle(cv, boxes, seed=0, n=10):
    """редкие снежинки на свободной панели (не на слотах и плитках)"""
    rnd = random.Random(seed)
    k = 0; tries = 0
    while k < n and tries < 400:
        tries += 1
        x, y = rnd.randrange(4, cv.w - 4), rnd.randrange(TOP + 18, cv.h - 8)
        if any(bx - 3 <= x <= bx + bw + 2 and by - 3 <= y <= by + bh + 2 for bx, by, bw, bh in boxes): continue
        if cv.get(x, y)[:3] != P: continue
        if any(cv.get(x + a, y + b)[:3] != P for a in (-2, 0, 2) for b in (-2, 0, 2)): continue
        flake(cv, x, y, mix(P, P_SH, .55), big=rnd.random() < .3); k += 1


def busy(n):
    """занятые области сундука и инвентаря (для разбрасывания снежинок)"""
    return []


# ================================================================ меню (в стиле /kits)
# Слоты, карточки, спрайты и шрифт подписей — из redraw_stormrise_menus (меню /kits, /menu),
# чтобы зимние меню выглядели как остальные меню сервера. Снег — только на рамке.
from PIL import ImageDraw
import redraw_stormrise_menus as K

KS_EDGE = (0x88, 0x7A, 0x78); KS_SH = (0xA2, 0x9B, 0x99); KS_FACE = (0xC8, 0xBF, 0xB8); KS_HI = (0xEA, 0xE1, 0xCF)


def kslot(cv, c, r):
    """слот как в /kits: тёмный кант, тень сверху-слева, свет снизу-справа"""
    x, y = cx(c), cy(r)
    for j in range(18):
        for i in range(18):
            if i in (0, 17) or j in (0, 17): col = KS_EDGE
            elif j == 1 or i == 1: col = KS_SH
            elif j == 16 or i == 16: col = KS_HI
            else: col = KS_FACE
            cv.put(x + i, y + j, col)


def kslots(cv, cells):
    for c, r in cells: kslot(cv, c, r)


def board(cv, x, y, w, h, kind):
    K.display_face(ImageDraw.Draw(cv.im), x, y, w, h, kind)


def cell_board(cv, c, r, wc, hc, kind):
    """карточка на месте клеток: как кнопки /kits (x = 8+18c, ширина 18n-2)"""
    x, y = cx(c) + 1, cy(r) + 1
    w, h = 18 * wc - 2, 18 * hc - 2
    corners = [(x, y), (x + w - 1, y), (x, y + h - 1), (x + w - 1, y + h - 1)]
    under = {p: cv.im.getpixel(p) for p in corners}
    board(cv, x, y, w, h, kind)
    import round_tiles as RT   # скругление и кант как у плиток остальных меню
    oc = tuple(int(K.BOARDS[kind][0][i:i + 2], 16) for i in (1, 3, 5))
    RT.round_tile(cv.im, x, y, w, h, oc)
    for p in corners:
        if cv.im.getpixel(p)[3] == 0: cv.im.putpixel(p, under[p])
    return x, y, w, h


def label_card(cv, c, r, wc, text, kind, icon=None):
    """подпись-карточка в одну клетку высотой (как «Назад» в /kits)"""
    x, y, w, h = cell_board(cv, c, r, wc, 1, kind)
    d = ImageDraw.Draw(cv.im)
    _, shadow, local, mid, light, _ = K.BOARDS[kind]
    if icon:
        tw, _ = K.letters(text)
        gx = x + (w - tw - 14) // 2
        d.line((gx + 3, y + 13, gx + 12, y + 13), mid); d.line((gx + 4, y + 14, gx + 12, y + 14), local)
        K.put_sprite(d, icon, gx + 7, y + 13, shadow)
        K.caption(d, gx + 14, y + 4, x + w - gx - 15, text, shadow=K.BOARDS[kind][0])
    else:
        K.caption(d, x + 1, y + 4, w - 2, text, center=True, shadow=K.BOARDS[kind][0])


def icon_card(cv, c, r, kind, icon):
    """карточка 16x16 со спрайтом на подставке"""
    x, y, w, h = cell_board(cv, c, r, 1, 1, kind)
    d = ImageDraw.Draw(cv.im)
    _, shadow, local, mid, light, _ = K.BOARDS[kind]
    d.line((x + 3, y + 13, x + 12, y + 13), mid); d.line((x + 4, y + 14, x + 12, y + 14), local)
    K.put_sprite(d, icon, x + 8, y + 13, shadow)


def big_card(cv, c, r, wc, hc, kind, icon, text):
    """большая карточка: крупный спрайт (x2) по центру и подпись снизу"""
    x, y, w, h = cell_board(cv, c, r, wc, hc, kind)
    d = ImageDraw.Draw(cv.im)
    _, shadow, local, mid, light, _ = K.BOARDS[kind]
    first, second, pixels = K.SPRITES[icon]
    ramp = dict(zip("a12345ABCDEF", K.MATERIALS[first] + K.MATERIALS[second])); ramp["b"] = ramp["1"]
    rows = pixels.split(); sw = max(map(len, rows)); sh = len(rows)
    left = x + (w - 2 * sw) // 2; floor = y + h - 15; top = floor - 2 * sh
    d.line((left + 2, floor, left + 2 * sw - 1, floor), mid); d.line((left + 4, floor + 1, left + 2 * sw - 3, floor + 1), local)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.': d.rectangle((left + 2 * i, top + 2 * j, left + 2 * i + 1, top + 2 * j + 1), ramp[ch])
    K.caption(d, x + 1, y + h - 12, w - 2, text, center=True, shadow=K.BOARDS[kind][0])


def m_menu():
    n = 5; cv = base(214, n)
    big_card(cv, 1, 1, 3, 3, 'blue', 'gift', 'Адвент')
    kslots(cv, [(4, 1), (4, 2), (4, 3)])
    big_card(cv, 5, 1, 3, 3, 'pine', 'pouch', 'Магазин')
    kslots(cv, [(1, 4), (3, 4), (5, 4), (7, 4)])
    return cv


# раскладка дверей адвента (31 дверь + 3 пустые ниши) — как у старой текстуры:
# (столбец, ряд, ширина, высота, цвет) в клетках сундука
ADVENT_DOORS = [
    (0, 1, 1, 1, 'b'), (1, 1, 2, 2, 'y'), (3, 1, 1, 1, 'r'), (4, 1, 2, 1, 'b'), (6, 1, 1, 1, 'g'), (8, 1, 1, 2, 'g'),
    (0, 2, 1, 1, 'g'), (3, 2, 1, 1, 'b'), (4, 2, 1, 1, 'r'), (5, 2, 1, 2, 'g'), (6, 2, 2, 1, 'r'),
    (0, 3, 2, 1, 'r'), (3, 3, 1, 1, 'r'), (4, 3, 1, 1, 'b'), (6, 3, 1, 1, 'b'), (7, 3, 1, 2, 'g'), (8, 3, 1, 1, 'b'),
    (0, 4, 1, 1, 'g'), (1, 4, 1, 1, 'b'), (2, 4, 2, 1, 'g'), (4, 4, 1, 1, 'r'), (5, 4, 1, 2, 'b'), (6, 4, 1, 1, 'r'), (8, 4, 1, 1, 'r'),
    (0, 5, 1, 1, 'b'), (1, 5, 1, 1, 'r'), (2, 5, 1, 1, 'b'), (3, 5, 1, 1, 'r'), (6, 5, 1, 1, 'g'), (7, 5, 1, 1, 'b'), (8, 5, 1, 1, 'g'),
]
ADVENT_HOLES = [(7, 1), (2, 3), (4, 5)]
DOOR_KIND = {'b': 'blue', 'r': 'red', 'g': 'pine', 'y': 'amber'}


def m_advent():
    n = 6; cv = base(232, n)
    kslots(cv, [(0, 0), (7, 0), (8, 0)])
    label_card(cv, 1, 0, 6, 'Открывайте каждый день', 'violet')
    for (c, r, w, h, col) in ADVENT_DOORS:
        x, y, W, H = cell_board(cv, c, r, w, h, DOOR_KIND[col])
        if col == 'y':
            d = ImageDraw.Draw(cv.im)
            K.put_sprite(d, 'gift', x + W // 2, y + H - 4, K.BOARDS['amber'][1])
    kslots(cv, ADVENT_HOLES)
    return cv


def m_advent_day():
    n = 3; cv = base(178, n)
    label_card(cv, 2, 0, 5, 'Награды дня', 'berry', icon='gift')
    kslots(cv, [(c, 1) for c in range(1, 8)])
    kslots(cv, [(0, 2), (4, 2), (8, 2)])
    return cv


def m_shop():
    n = 6; cv = base(232, n)
    label_card(cv, 2, 0, 5, 'Зимние товары', 'teal', icon='snowflake')
    kslots(cv, [(c, r) for r in range(1, 5) for c in range(1, 8)])
    kslots(cv, [(0, 5), (3, 5), (4, 5), (5, 5), (8, 5)])
    return cv


def m_pass_levels():
    n = 6; cv = base(232, n)
    icon_card(cv, 0, 1, 'teal', 'snowflake'); icon_card(cv, 8, 1, 'teal', 'snowflake')
    icon_card(cv, 0, 3, 'amber', 'crown'); icon_card(cv, 8, 3, 'amber', 'crown')
    kslots(cv, [(c, 1) for c in range(1, 8)] + [(c, 2) for c in range(9)] + [(c, 3) for c in range(1, 8)])
    kslots(cv, [(c, 4) for c in (0, 2, 4, 6, 8)])
    kslots(cv, [(0, 5), (8, 5)])
    label_card(cv, 2, 5, 5, 'Премиум', 'amber', icon='crown')
    return cv


def m_pass_quests():
    n = 6; cv = base(232, n)
    for r, kind, icon, text in ((1, 'amber', 'star', 'Ежедневные'), (3, 'violet', 'orb', 'Еженедельные')):
        icon_card(cv, 0, r, kind, icon)
        kslots(cv, [(c, r) for c in range(2, 7)])
        label_card(cv, 2, r + 1, 5, text, kind)
    kslots(cv, [(0, 5), (4, 5), (8, 5)])
    return cv


def m_pass_premium():
    n = 4; cv = base(196, n)
    kslots(cv, [(2, 1), (4, 1), (5, 1), (7, 1), (4, 2), (5, 2)])
    icon_card(cv, 2, 2, 'amber', 'star'); icon_card(cv, 7, 2, 'amber', 'star')
    kslots(cv, [(0, 3), (8, 3)])
    return cv


def m_events_header():
    """шапка для меню ивентов (256x88): три значка над плашкой 176px"""
    cv = Cv(256, 88)
    # плашка: x 40..215, y 65..87 — кремовая рамка + тёмная полоса
    for y in range(65, 88):
        for x in range(40, 216):
            if (x in (40, 215)) and y == 65: continue
            if x in (40, 215) or y == 65: c = O
            elif y == 66 or x == 41: c = P_HI
            elif x == 214: c = P_SH
            else: c = P
            cv.put(x, y, c)
    for y in range(69, 84):
        for x in range(44, 212):
            if x in (44, 211) and y in (69, 83): continue
            if x in (44, 211) or y in (69, 83): c = O
            elif y == 70: c = H_RIM2
            elif y == 82: c = H_LO
            else: c = H_BG
            cv.put(x, y, c)
    garland(cv, 46, 209, 85, seed=12, sag=1, period=12) if False else None
    snow_cap(cv, 41, 214, 65, seed=13, hmax=3)
    # значки: слева и справа — скруглённые квадраты 30x30, в центре — шестигранник
    def round_badge(x, y, w, h, col, ico):
        cv.paste(ctile(w, h, col, seed=x, stripes=False), x, y)
        snow_cap(cv, x + 2, x + w - 3, y + 1, seed=x, hmax=2, out=False)
        cv.paste(ico.im, x + (w - ico.n) // 2, y + (h - ico.n) // 2 + 1)
    round_badge(68, 33, 30, 31, ICE, i_clock(22))
    round_badge(158, 33, 30, 31, GREEN, i_sword(22))
    hexagon(cv, 108, 20, 42, 45, VIOLET)
    bolt = i_bolt(22); cv.paste(bolt.im, 129 - 11, 31)
    return cv


def hexagon(cv, x, y, w, h, col):
    pts = [(x + w // 2, y), (x + w - 1, y + h // 4), (x + w - 1, y + h - 1 - h // 4), (x + w // 2, y + h - 1), (x, y + h - 1 - h // 4), (x, y + h // 4)]
    m = poly(pts)
    inner = poly([(round((a - x - w / 2) * .84 + x + w / 2), round((b - y - h / 2) * .86 + y + h / 2)) for a, b in pts])
    ys = [p[1] for p in m]; y0, y1 = min(ys), max(ys)
    for (a, b) in m:
        edge = any((a + da, b + db) not in m for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge: cv.put(a, b, O); continue
        t = (b - y0) / max(1, y1 - y0)
        if (a, b) in inner: c = shade(col, 1.12 - .4 * t + .1 * (1 - (a - x) / w))
        else: c = shade(col, 1.35 if (b < y + h / 2 and a < x + w / 2 + 6) else .7)
        cv.put(a, b, c)
    snow_cap(cv, x + w // 2 - 8, x + w // 2 + 8, y + 5, seed=3, hmax=2, out=False)


def i_clock(n=22):
    i = Ico(n)
    i.shape(ell(10.5, 11, 9, 9), (0xF6, 0xC0, 0x3E))
    i.shape(ell(10.5, 11, 6.6, 6.6), (0xF7, 0xF2, 0xE8), flat=True)
    i.dots([(10, 6), (10, 7), (10, 8), (10, 9), (10, 10), (11, 11), (12, 12), (13, 12)], O)
    i.dots([(10, 5), (16, 11), (10, 17), (4, 11)], P_SH)
    i.dots([(7, 6), (6, 7)], (255, 255, 255))
    return i


def i_sword(n=22):
    i = Ico(n)
    i.shape(line(7, 13, 18, 2, 3), (0xA9, 0xE6, 0xF2))
    i.shape(line(3, 12, 9, 18, 2), GOLD)
    i.shape(line(3, 18, 6, 15, 2), WOOD)
    i.put(2, 19, GOLD); i.put(3, 19, GOLD)
    return i


def i_bolt(n=22):
    i = Ico(n)
    pts = poly([(12, 0), (4, 12), (10, 12), (7, 21), (17, 8), (11, 8), (15, 0)])
    i.shape(pts, (0xF8, 0xD0, 0x4A))
    return i


MENUS = {
    'menu': m_menu, 'advent': m_advent, 'advent_day': m_advent_day, 'shop': m_shop,
    'pass_levels': m_pass_levels, 'pass_quests': m_pass_quests, 'pass_premium': m_pass_premium,
    'events_header': m_events_header,
}


# названия, вписанные в шапку (как в /free): плагин свой заголовок больше не пишет
HEADERS = {'menu': 'Зимний ивент', 'advent': 'Адвент-календарь', 'advent_day': 'Подарок дня',
           'shop': 'Зимний магазин', 'pass_levels': 'Зимний пропуск', 'pass_quests': 'Задания пропуска',
           'pass_premium': 'Премиум пропуск'}
FREE_HEADER = os.path.join(ROOT, 'assets/stormrise/textures/gui/menu_header/free/main.png')


def free_header(label):
    """шапка 158x21 из /free: фон без надписи + название тем же жирным шрифтом по центру"""
    from pixfont import text_bitmap
    im = Image.open(FREE_HEADER).convert('RGBA'); px = im.load()
    for y in range(5, 16):                  # стереть старую надпись фоном строки
        bg = px[8, y]
        for x in range(8, im.width - 8): px[x, y] = bg
    w, pts = text_bitmap(label.upper())
    assert w <= im.width - 16, (label, w)
    x0 = (im.width - w) // 2
    for (x, y) in pts: px[x0 + x, 8 + y] = (0xFF, 0xF1, 0xD7, 255)
    return im


def main():
    out = GUI
    if '--out' in sys.argv: out = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(out, exist_ok=True)
    for name, fn in MENUS.items():
        cv = fn()
        if name != 'events_header':      # нижняя кромка рамки поверх содержимого
            n = (cv.h - 41) // 18; fr = house_frame(n)
            cv.paste(fr.crop((0, cv.h - 2, 176, cv.h)), 0, cv.h - 2)
            cv.im.alpha_composite(free_header(HEADERS[name]), (9, TOP - 4))   # там же, где шапка /free
            bottom_drifts(cv)                                  # снег по нижней кромке панели
        old = Image.open(os.path.join(GUI, name + '.png'))
        assert cv.im.width == old.width, (name, cv.im.size, old.size)
        p = os.path.join(out, name + '.png'); cv.im.save(p); print(p)


if __name__ == '__main__':
    main()
